"""Enterprise document retrieval interface and shared on-disk corpus loader.

Defines the `Retriever` interface that the rest of the agent (Controller,
Evaluator) depends on, plus the `Document` model and disk-loading/tokenizing
utilities shared by any concrete implementation. The production
implementation — `VultrRetriever` in `backend/retrieval/vultr_retriever.py`
— semantically ranks candidates via Vultr's VultronRetrieverCore reranking
API; nothing in this module ranks documents itself.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class Document:
    """A single enterprise document loaded from the local dataset."""

    id: str
    category: str
    title: str
    summary: str
    content: str
    references: list[str] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)


class Retriever(ABC):
    """Interface for searching enterprise documents.

    Kept deliberately narrow (one `search` method) so alternate backends can
    be dropped in later without touching any code that consumes a
    `Retriever` — the Controller and Evaluator depend only on this.
    """

    @abstractmethod
    def search(
        self,
        query: str,
        category: str | None = None,
        top_k: int = 5,
        seen_ids: set[str] | None = None,
    ) -> list[Document]:
        """Return documents relevant to `query`, optionally filtered to `category`.

        When `seen_ids` is provided, implementations should prefer documents not
        already retrieved in earlier investigation steps.
        """
        raise NotImplementedError


def load_documents_from_disk(data_dir: Path) -> list[Document]:
    """Load every enterprise document from `<data_dir>/<category>/*.json`.

    Shared by any `Retriever` implementation that needs the raw corpus as
    candidates — e.g. `VultrRetriever` hands these to Vultr's reranking API.
    """
    if not data_dir.exists():
        return []
    documents: list[Document] = []
    for category_dir in sorted(p for p in data_dir.iterdir() if p.is_dir()):
        for doc_path in sorted(category_dir.glob("*.json")):
            documents.append(_load_document(doc_path, category_dir.name))
    return documents


def _load_document(path: Path, category: str) -> Document:
    with path.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)
    return Document(
        id=str(raw.get("id", path.stem)),
        category=category,
        title=str(raw.get("title", "")),
        summary=str(raw.get("summary", "")),
        content=str(raw.get("content", "")),
        references=list(raw.get("references", [])),
        raw=raw,
    )


# Common filler words that appear in almost every query/document and carry no
# topical signal on their own — stripping them keeps entity/keyword extraction
# focused on the actual subject of the search instead of incidental overlaps.
_STOPWORDS = frozenset(
    {
        "a", "an", "the", "of", "for", "and", "or", "to", "in", "on", "with",
        "about", "is", "are", "was", "were", "be", "been", "being", "this",
        "that", "these", "those", "it", "its", "as", "by", "at", "from",
        "into", "we", "should", "would", "could", "will", "can", "do",
        "does", "did", "not", "no", "if", "so", "than", "then", "what",
        "which", "who", "whom", "there", "here", "our", "us", "their",
        "they", "you", "your", "i", "but", "all", "any", "how", "why",
        "proposal", "proposed", "investigate", "investigation", "please",
        "review", "consider", "decision", "check", "regarding", "related",
    }
)


def tokenize_text(text: str) -> list[str]:
    """Lowercase and split `text` into alphanumeric tokens."""
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    return [tok for tok in cleaned.split() if tok]


def extract_query_terms(query: str) -> list[str]:
    """Tokenize `query` and drop stopwords/very short tokens that carry no signal.

    Used by `VultrRetriever` to identify a query's main entities/keywords for
    its local relevance-filtering pass on top of the semantic rerank score.
    """
    return [tok for tok in tokenize_text(query) if tok not in _STOPWORDS and len(tok) > 2]
