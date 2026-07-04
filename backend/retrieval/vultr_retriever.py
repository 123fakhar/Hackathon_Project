"""Retrieval backed by Vultr's VultronRetrieverCore reranking models.

VultronRetrieverCore (Flash/Core/Prime) is a real model family on Vultr
Serverless Inference, exposed only through `POST /v1/rerank` — there is no
embeddings route for it (confirmed against Vultr's own docs and this
project's live account; see
https://docs.vultr.com/how-to-rank-documents-with-vultronretriever-on-vultr-serverless-inference).
Given a query and a list of plain-text (or page-image) documents, it returns
those documents reordered by relevance with a `relevance_score`.

This is the sole production retriever: it retrieves candidate documents from
the local enterprise dataset on disk, semantically ranks them via
VultronRetrieverCore, and returns the top-k `Document` objects — no
keyword-only ranking is used. It never generates decisions, summaries, or
citations; it only ranks and returns `Document` objects, so `Controller`
needs no changes.

On top of the API's semantic relevance_score, `search()` applies a local
precision pass: documents whose title/summary/content actually contain the
query's main entities/keywords are boosted, documents that share none of them
are penalized, and anything left scoring far below the best result for that
query is dropped as obviously unrelated before `top_k` is applied. This
catches cases where the reranker judges something topically-adjacent-but-off
(e.g. a different API's incident report) as superficially similar.

Not batched: the local dataset (tens of documents) sits far under the ~1MB
per-request body limit the API imposes, so every call sends the full
(optionally category-scoped) candidate set in one request. Larger corpora
would need the batching pattern from Vultr's own docs.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import requests

from backend.config import settings
from backend.llm.retry import call_with_retry, is_transient_request_error
from backend.retrieval.retriever import (
    Document,
    Retriever,
    extract_query_terms,
    load_documents_from_disk,
    tokenize_text,
)

logger = logging.getLogger(__name__)

_RERANK_TIMEOUT_SECONDS = 30

# A candidate must keep at least this fraction of the *best* combined score in
# its own query's results to be considered related at all. Vultr's rerank
# scores are only meaningful relative to other results for the same query
# (per Vultr's own docs), never across different queries, so the cutoff must
# be relative rather than a fixed absolute number.
_RELATIVE_SCORE_FLOOR = 0.35

# How far a document with zero query-entity overlap gets down-weighted versus
# one with full overlap: 1.0 = no penalty, 0.0 = zeroed out. Kept above 0 so a
# document the reranker scored very highly isn't discarded purely for using
# different wording than the query.
_MIN_ENTITY_MULTIPLIER = 0.2

# Documents already retrieved in earlier investigation steps are down-weighted so
# each round surfaces fresh evidence. A seen document can still rank highly if no
# unseen alternative clears the relevance floor or its raw score is substantially
# stronger than the best unseen candidate.
_SEEN_DOCUMENT_MULTIPLIER = 0.35
_SEEN_REUSE_SCORE_RATIO = 1.45


class VultrRetrieverError(RuntimeError):
    """Raised when a call to Vultr's /v1/rerank endpoint fails or is unusable."""


class VultrRetriever(Retriever):
    """Production retriever: reranks the local document corpus via VultronRetrieverCore.

    Documents are loaded once from `<data_dir>/<category>/*.json`, then for
    each `search()` call the (optionally category-filtered) candidates are
    sent to `POST /v1/rerank` and returned in the API's relevance order,
    refined by a local entity-overlap precision pass (see module docstring).
    """

    def __init__(
        self,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        data_dir: Optional[Path] = None,
    ) -> None:
        if not (api_key or settings.vultr_api_key):
            raise VultrRetrieverError(
                "VULTR_API_KEY is not set. Add it to your .env before using VultrRetriever."
            )
        self._model = model or settings.vultr_retriever_model
        self._api_key = api_key or settings.vultr_api_key
        self._base_url = (base_url or settings.vultr_base_url).rstrip("/")
        self._data_dir = data_dir or settings.data_dir
        self._documents: list[Document] = []
        self._loaded = False
        logger.info("VultrRetriever ready (model=%s, base_url=%s)", self._model, self._base_url)

    @property
    def document_count(self) -> int:
        """Number of enterprise documents loaded from disk."""
        self._ensure_loaded()
        return len(self._documents)

    def validate_corpus(self) -> int:
        """Load the corpus and fail fast if no enterprise documents were found.

        Returns:
            The number of documents indexed.

        Raises:
            VultrRetrieverError: If the data directory is missing, empty, or
                contains no loadable JSON documents.
        """
        self._ensure_loaded()
        count = len(self._documents)
        if count == 0:
            raise VultrRetrieverError(
                f"No enterprise documents were found under {self._data_dir}. "
                "Ensure DATA_DIR points at the DecisionForge dataset "
                "(expected layout: <DATA_DIR>/<category>/*.json)."
            )
        return count

    def search(
        self,
        query: str,
        category: Optional[str] = None,
        top_k: int = 5,
        seen_ids: Optional[set[str]] = None,
    ) -> list[Document]:
        """Return up to `top_k` documents most relevant to `query` per VultronRetrieverCore.

        The API's semantic relevance_score is combined with a local
        entity-overlap check (does the document actually mention the query's
        main keywords?), then anything scoring far below the best match for
        this query is dropped as obviously unrelated — so fewer than `top_k`
        documents may come back if that's all that's genuinely relevant.

        When `seen_ids` is provided, documents already retrieved in earlier
        investigation steps are penalized so the loop progressively explores
        new evidence instead of rereading the same handful of records.

        Raises:
            VultrRetrieverError: If the rerank request fails or returns unusable data.
        """
        self._ensure_loaded()

        candidates = self._documents
        if category is not None:
            candidates = [doc for doc in candidates if doc.category == category]
        if not candidates:
            return []

        seen = seen_ids or set()
        ranked = self._rerank(query, candidates)
        entities = _query_entities(query, category)
        overlaps = {index: _entity_overlap_ratio(candidates[index], entities) for index, _ in ranked}

        if entities and max(overlaps.values(), default=0.0) == 0.0:
            # Not one candidate mentions any of the query's main entities anywhere —
            # the whole batch is unrelated. Returning the "least bad" semantic
            # near-miss here would be worse than reporting no evidence found.
            return []

        scored: list[tuple[int, float, float]] = []
        for index, relevance_score in ranked:
            raw_score = _combined_score(relevance_score, overlaps[index])
            if raw_score <= 0:
                continue
            novelty_multiplier = (
                _SEEN_DOCUMENT_MULTIPLIER
                if candidates[index].id in seen
                else 1.0
            )
            scored.append((index, raw_score, raw_score * novelty_multiplier))

        if not scored:
            return []

        scored.sort(key=lambda pair: pair[2], reverse=True)
        best_adjusted = scored[0][2]
        score_floor = best_adjusted * _RELATIVE_SCORE_FLOOR
        related = [
            (index, raw_score, adjusted_score)
            for index, raw_score, adjusted_score in scored
            if adjusted_score >= score_floor
        ]

        selected: list[Document] = []
        selected_ids: set[str] = set()
        unseen_related = [
            (index, raw_score, adjusted_score)
            for index, raw_score, adjusted_score in related
            if candidates[index].id not in seen
        ]
        best_unseen_score = unseen_related[0][1] if unseen_related else 0.0

        for index, raw_score, adjusted_score in related:
            if len(selected) >= top_k:
                break
            doc = candidates[index]
            if doc.id in selected_ids:
                continue
            if doc.id in seen:
                if unseen_related and raw_score < best_unseen_score * _SEEN_REUSE_SCORE_RATIO:
                    continue
                logger.info(
                    "Reusing %s because it remains the highest-confidence evidence "
                    "among the retrieved candidates for this query.",
                    doc.id,
                )
            selected.append(doc)
            selected_ids.add(doc.id)

        return selected

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        self._documents = load_documents_from_disk(self._data_dir)
        self._loaded = True
        if not self._documents:
            raise VultrRetrieverError(
                f"No enterprise documents were found under {self._data_dir}. "
                "Ensure DATA_DIR points at the DecisionForge dataset "
                "(expected layout: <DATA_DIR>/<category>/*.json)."
            )

    def _rerank(self, query: str, candidates: list[Document]) -> list[tuple[int, float]]:
        """Call POST /v1/rerank and return every candidate's (index, relevance_score).

        Requests the full ranking (`top_n` = every candidate), not just the
        final `top_k`, so `search()` can run its local entity-overlap and
        obviously-unrelated filtering across the whole candidate set before
        truncating — filtering an already API-truncated list would risk
        cutting off documents the precision pass should have kept or dropped.

        Request/response shape confirmed live against this project's Vultr
        account and matches Vultr's published docs for plain-text documents:

            POST {base_url}/rerank
            {"model": ..., "query": ..., "documents": [str, ...], "top_n": int}

            -> {"results": [{"index": int, "relevance_score": float,
                              "document": {"text": str}}, ...]}
        """
        texts = [_document_text(doc) for doc in candidates]
        payload = {
            "model": self._model,
            "query": query,
            "documents": texts,
            "top_n": len(texts),
        }
        logger.info("Vultron rerank request: model=%s candidates=%d", self._model, len(texts))
        try:
            response = call_with_retry(
                lambda: _post_rerank(self._base_url, self._api_key, payload),
                is_retryable=is_transient_request_error,
                label="Vultron rerank",
            )
        except requests.RequestException as exc:
            logger.error("Vultron rerank request failed: %s", exc)
            raise VultrRetrieverError(f"Vultron rerank request failed: {exc}") from exc

        try:
            body = response.json()
            results = body["results"]
            ranked = [(int(item["index"]), float(item["relevance_score"])) for item in results]
        except (ValueError, KeyError, TypeError) as exc:
            logger.error("Vultron rerank response was malformed: %s", exc)
            raise VultrRetrieverError(f"Vultron rerank returned an unexpected response shape: {exc}") from exc

        logger.info("Vultron rerank response: %d ranked results", len(ranked))
        return ranked


def _post_rerank(base_url: str, api_key: str, payload: dict) -> requests.Response:
    """POST to /v1/rerank and raise on non-success so retries cover HTTP error statuses."""
    response = requests.post(
        f"{base_url}/rerank",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=_RERANK_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response


def _query_entities(query: str, category: Optional[str]) -> list[str]:
    """Extract the query's main entities/keywords, excluding category boilerplate.

    Planner/Evaluator queries are often phrased like "<subject> <category name>"
    (e.g. "Legacy Invoicing API architecture decisions" for the
    architecture_decisions category). When scoped to that category, every
    candidate trivially "is" an architecture decision, so words like
    "architecture"/"decisions" match everything in the category and tell us
    nothing about which one is actually on-topic. Stripping the category's own
    words keeps only the terms that actually distinguish the subject.
    """
    terms = extract_query_terms(query)
    if not category:
        return terms
    category_words = set(tokenize_text(category.replace("_", " ")))
    filtered = [term for term in terms if term not in category_words]
    return filtered or terms  # don't end up with zero signal if that strips everything


def _document_text(doc: Document) -> str:
    """Flatten a Document into the plain-text shape /v1/rerank expects.

    Title and summary are repeated ahead of the body so the reranker's
    limited context budget still sees the most identifying text first for
    longer documents.
    """
    parts = [doc.title, doc.summary, doc.content]
    return "\n\n".join(part for part in parts if part)


def _entity_overlap_ratio(doc: Document, entities: list[str]) -> float:
    """Fraction (weighted by field) of the query's main entities/keywords that
    actually appear in this document. 1.0 = every entity appears in the
    title, 0.0 = none appear anywhere in title/summary/content. Title hits
    count for more than summary hits, which count for more than body hits.
    """
    if not entities:
        return 1.0  # nothing distinctive to check for; don't penalize on this signal
    title_terms = set(tokenize_text(doc.title))
    summary_terms = set(tokenize_text(doc.summary))
    content_terms = set(tokenize_text(doc.content))

    total = 0.0
    for term in entities:
        if term in title_terms:
            total += 1.0
        elif term in summary_terms:
            total += 0.6
        elif term in content_terms:
            total += 0.3
    return total / len(entities)


def _combined_score(relevance_score: float, entity_overlap_ratio: float) -> float:
    """Blend Vultron's semantic relevance_score with the local entity-overlap ratio.

    Full entity overlap leaves the semantic score untouched; zero overlap
    scales it down to `_MIN_ENTITY_MULTIPLIER`. This lets genuinely relevant
    documents phrased differently from the query still rank well, while
    documents that don't mention the query's subject at all get penalized
    even if the reranker judged them superficially similar.
    """
    multiplier = _MIN_ENTITY_MULTIPLIER + (1 - _MIN_ENTITY_MULTIPLIER) * entity_overlap_ratio
    return relevance_score * multiplier
