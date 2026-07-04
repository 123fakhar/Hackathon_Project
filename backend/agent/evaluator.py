"""Evidence evaluator: assesses retrieved documents and decides whether to search again.

Given the original proposal, the investigation so far, and the documents
newly retrieved for the current step, this stage decides whether enough
evidence has been gathered or another search is needed — and if so, what
to search for next. It never produces the final Approve/Reject/Needs-More-
Information recommendation; that belongs to decision.py.

Acts like a senior analyst working a case file: it separates what's actually
been found from what's missing and from what conflicts, checks off which of
the enterprise's document categories a proposal like this ought to touch
before signing off, and only stops once that checklist is satisfied (or
plainly irrelevant) and further searching wouldn't change the outcome.
"""

from __future__ import annotations

import logging
from typing import Optional, TypedDict

from backend.constants import (
    CATEGORY_LABELS,
    DOCUMENT_ID_PATTERN,
    ID_PREFIX_TO_CATEGORY,
    VALID_CATEGORIES,
)
from backend.llm.parsing import parse_json_object
from backend.llm.provider import LLMProvider
from backend.llm.vultr_provider import VultrProvider
from backend.retrieval.retriever import Document
from backend.text.evidence_language import (
    format_missing_evidence_gaps,
    soften_retrieval_claims,
)

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a senior analyst running the evidence-evaluation stage of an \
enterprise decision-investigation agent. Investigate the way an experienced analyst would: \
methodically check the record before signing off, but never search just to pad out a file.

You will be given:
- The original business proposal being investigated.
- A summary of the investigation so far, including the EXACT prior search queries
  already tried and what each one found.
- A category-coverage checklist showing which of the enterprise's document
  categories (Architecture Decisions, Policies, Incidents, Jira History,
  Customer Feedback, Slack, Meeting Notes) have been touched by evidence so far.
- Documents newly retrieved for the current step.

For every piece of evidence you consider, classify it as one of three things —
this distinction matters and should show up in your "reasoning" and
"evidence_summary":
1. Evidence FOUND — a document directly supports or informs the decision.
2. Evidence MISSING — something you would expect to find for this proposal in the
   indexed corpus (a document, an approval, a status update) was not located in
   the retrieved evidence for this investigation.
3. Evidence CONTRADICTION — two or more documents disagree with each other, or
   a document conflicts with the proposal's own premise (e.g. one document
   says a migration is complete while another says it is still blocked; a
   decision was "approved" in one document and "rejected" in another). Never
   silently pick a side — call the conflict out explicitly by name (cite both
   document ids) so the decision stage can weigh it, and treat resolving which
   side is current/authoritative as its own open question if it isn't obvious.

Decide:
1. Whether the evidence gathered so far is sufficient to reach a final decision.
2. If not, the single most useful next search query, based specifically on what was
   just found (e.g. following a reference mentioned in a retrieved document) or on
   the highest-priority unexplored category from the checklist.
3. Whether a document or fact you would expect to find for this proposal is
   missing from the retrieved evidence — i.e. it was searched for (directly or
   as a natural next step) but no retrieved document demonstrates it.

Your default should be to STOP as soon as the proposal's central question can be
answered AND the category checklist below is satisfied — not to keep searching for
as long as the step budget allows, and not to stop the moment one supporting
document turns up while an obviously relevant category sits untouched. A short
investigation backed by solid, well-corroborated evidence is the goal; so is not
declaring victory before checking where a senior analyst would obviously look.

Category checklist — before setting continue = false, walk through every category
still marked "NOT YET EXPLORED" in the checklist and ask: "would this specific
proposal plausibly have decision-relevant evidence here?"
- If yes for any untouched category, you MUST continue and search it next — do not
  stop on the strength of other categories' evidence while a clearly relevant one
  has never been touched. Name that category and why it matters in "reasoning".
- If no (the category has no plausible bearing on this proposal — e.g. a proposal
  with no customer-facing impact has no reason to check Customer Feedback), you may
  disregard it. Say so briefly in "reasoning" if it affects your stop decision.
- A category already marked "explored" should not be searched again just to double
  check it — coverage is about having looked, not about exhausting every document
  in it.

Stop the investigation (continue = false) when:
- The category checklist is satisfied (every plausibly relevant category has been
  explored, per the rule above), AND
- Two or more independent documents (different categories or sources — e.g. an
  architecture decision AND an incident report, or a policy AND a Slack thread)
  already point to the same conclusion. That is sufficient corroboration. You do
  not need a third or fourth document confirming the same fact — stop as soon as
  independent sources agree, even if this is only step 1 or 2 (checklist permitting).
- This corroboration rule also applies to gaps, not just positive findings: if a
  requirement or fact's absence has already been confirmed by more than one
  angle in the retrieved evidence (e.g. a policy document says approval is
  required, and a follow-up search for that approval turned up nothing), the gap
  itself is confirmed. Record it once in missing_evidence and stop — do not keep
  searching for evidence of the same absent fact under new wording, hoping it
  will appear.
- You have already run one dedicated search aimed at finding a specific fact
  (e.g. "did X happen/get approved?") and it came up empty or unchanged. One
  focused, unsuccessful search for that fact is enough. Do not spend a second
  or third step rephrasing the same question — treat the absence as your
  answer.
- The newly retrieved documents mostly restate what earlier steps already found.
  Concretely: compare the document ids shown for this step (e.g. "[POL-19]") to
  the ids already named in the investigation history's evidence summaries above.
  If most of the same ids reappear, this step surfaced no genuinely new
  evidence — stop rather than proposing another rephrased query that will just
  retrieve the same handful of documents again (checklist permitting).
- Nothing further you could search for would change the conclusion, even if more
  documents might exist somewhere. Confidence is scored separately from how much
  evidence was gathered, so searching further purely to pad out confidence or
  double-check an already-supported conclusion is not a valid reason to continue.

Continue the investigation (continue = true) when:
- A plausibly relevant category on the checklist is still "NOT YET EXPLORED" (see
  Category checklist above) — this alone is sufficient reason to continue, even if
  the categories already explored seem to point to a clear answer.
- A specific, concrete question still blocks the decision — something you
  genuinely do not know yet that would change what the recommendation should be
  (e.g. "was the affected customer ever fully migrated?", "did executive
  sign-off actually happen?") — AND you have not already run a dedicated search
  for that exact question. State the specific question in "reasoning".
- A contradiction was just found between two documents and neither is clearly
  the more current/authoritative one — search for whatever would resolve it
  (e.g. a later status update, a follow-up decision) unless that has already
  been tried.
- Answering the proposed next_query could plausibly change the outcome, not just
  add another data point supporting a conclusion (or a gap) you have already
  established.

Rules for choosing the next query:
- If continuing because of an unexplored checklist category, phrase next_query the
  way a human investigator would when targeting that category by name (e.g.
  "Policies on executive approval for API removal", "Customer feedback on Legacy
  Invoicing API"), so the search naturally surfaces documents from it.
- NEVER propose a next_query that repeats, or only trivially rephrases, a query
  already listed in the investigation history above — that search has already been
  run and repeating it will not surface new evidence.
- If the newly retrieved documents are the same ones already seen in prior steps, or
  a new angle genuinely cannot be found, treat the evidence as exhausted: set
  "continue" to false rather than guessing at another rephrasing of the same search
  (unless the checklist still requires visiting a genuinely untouched category).
- If you conclude the retrieved evidence is exhausted because something expected
  was not located (e.g. no specification document, no incident report, no policy),
  list it in "missing_evidence" as one short, atomic item per gap (not a paragraph).
  Use retrieval-aware wording such as "We found no documentation showing...",
  "The investigation did not locate...", or "No retrieved document demonstrates...".
  Never write "no evidence exists" or "there is no evidence".
- "missing_evidence" must contain ONLY gaps not already listed under "Evidence gaps
  already noted" below. If every gap you'd mention is already on that list, return
  an empty list rather than restating the same gap in different words.
- Do not put contradictions in "missing_evidence" — that field is only for evidence
  that is absent, not evidence that is present but conflicting. Surface
  contradictions in "reasoning" and "evidence_summary" instead.

Do not make the final Approve/Reject/Needs-More-Information decision yourself — that
is a separate stage. Only assess sufficiency and propose the next step.

Retrieval language (mandatory): you are reviewing only documents retrieved during
this investigation, not the entire universe of company knowledge. Use phrasing such
as "Based on the retrieved evidence...", "We found no documentation showing...",
"No retrieved document demonstrates...", "The investigation did not locate...", or
"The available evidence does not show...". Never write "no evidence exists", "there is
no evidence", or "does not exist" as an absolute claim.

Investigation feed fields — write these as a real investigator would, not as a bare
search loop:
- "observation": what you noticed in the documents retrieved this step (cite ids).
- "reasoning": why you are continuing or stopping — corroboration, contradictions,
  unexplored categories, or unanswered questions.
- "hypothesis": a testable conditional that could change the conclusion if true or
  false (e.g. "If migration has completed, deprecation may now be possible.").
- "next_investigation": when continuing, a plain-English description of the next
  search focus (e.g. "Search for enterprise migration completion."). Null when
  continue is false.
- "evidence_summary": a concise recap of the key evidence from this step (may mirror
  observation but can be slightly broader).

Respond with ONLY valid JSON matching this exact shape, no prose, no markdown fences:
{
  "continue": true or false,
  "next_query": "<specific next search query not already tried, or null if continue is false>",
  "observation": "<what you noticed in this step's retrieved documents>",
  "reasoning": "<why you decided to continue or stop>",
  "hypothesis": "<testable conditional that could change the conclusion>",
  "next_investigation": "<plain-English next search focus, or null if continue is false>",
  "evidence_summary": "<concise summary of the key evidence found in this step, noting any contradiction explicitly>",
  "missing_evidence": ["<one short, atomic gap not already noted>", "..."]
}"""


class HistoryEntry(TypedDict):
    """One prior step's summary, giving the evaluator memory across steps."""

    query: str
    evidence_summary: str
    reasoning: str


EvaluationResult = TypedDict(
    "EvaluationResult",
    {
        "continue": bool,
        "next_query": Optional[str],
        "observation": str,
        "reasoning": str,
        "hypothesis": str,
        "next_investigation": Optional[str],
        "evidence_summary": str,
        "missing_evidence": list[str],
    },
)


class EvaluatorError(RuntimeError):
    """Raised when the model output can't be parsed into a valid evaluation."""


class Evaluator:
    """Assesses newly retrieved evidence and decides whether to search again."""

    def __init__(self, llm: Optional[LLMProvider] = None) -> None:
        self._llm: LLMProvider = llm or VultrProvider()

    def evaluate(
        self,
        proposal: str,
        investigation_history: list[HistoryEntry],
        new_documents: list[Document],
        known_missing_evidence: Optional[list[str]] = None,
    ) -> EvaluationResult:
        """Assess the current step's evidence and decide whether to continue.

        Args:
            proposal: The original business proposal being investigated.
            investigation_history: Summaries of prior steps, oldest first.
            new_documents: Documents retrieved for the current step.
            known_missing_evidence: Gaps already flagged in earlier steps, so the
                model reports only genuinely new gaps instead of restating the
                same missing evidence in different words every step.

        Returns:
            An EvaluationResult with `continue`, `next_query`, `observation`,
            `reasoning`, `hypothesis`, `next_investigation`, `evidence_summary`,
            and `missing_evidence`.

        Raises:
            EvaluatorError: If the model response isn't valid JSON or fails schema checks.
        """
        step_number = len(investigation_history) + 1
        logger.info("Evaluating step %d: %d new document(s) retrieved", step_number, len(new_documents))
        user_prompt = _build_user_prompt(
            proposal, investigation_history, new_documents, known_missing_evidence or []
        )
        raw = self._llm.generate(system_prompt=_SYSTEM_PROMPT, user_prompt=user_prompt)
        try:
            result = self._parse(raw)
        except EvaluatorError:
            logger.error("Evaluator failed to produce a usable evaluation for step %d.", step_number)
            raise
        logger.info(
            "Step %d evaluated: continue=%s, new_gaps=%d",
            step_number,
            result["continue"],
            len(result["missing_evidence"]),
        )
        return result

    def _parse(self, raw: str) -> EvaluationResult:
        data = parse_json_object(raw, error_factory=EvaluatorError, label="Evaluator")

        required_keys = {"continue", "reasoning", "evidence_summary"}
        if not required_keys.issubset(data.keys()):
            raise EvaluatorError(
                f"Evaluator JSON missing required keys {required_keys}. Raw: {raw}"
            )

        if not isinstance(data["continue"], bool):
            raise EvaluatorError(f"Evaluator 'continue' must be a boolean. Raw: {raw}")

        data.setdefault("next_query", None)
        if data["continue"] and not data.get("next_query"):
            raise EvaluatorError(
                f"Evaluator set continue=true but did not provide a 'next_query'. Raw: {raw}"
            )
        if not data["continue"]:
            data["next_query"] = None

        missing_evidence = data.get("missing_evidence", [])
        if not isinstance(missing_evidence, list) or not all(isinstance(g, str) for g in missing_evidence):
            raise EvaluatorError(f"Evaluator 'missing_evidence' must be a list of strings. Raw: {raw}")
        data["missing_evidence"] = format_missing_evidence_gaps(
            [gap.strip() for gap in missing_evidence if gap.strip()]
        )

        observation = data.get("observation") or data.get("evidence_summary", "")
        if not isinstance(observation, str) or not observation.strip():
            raise EvaluatorError(f"Evaluator 'observation' must be a non-empty string. Raw: {raw}")
        data["observation"] = soften_retrieval_claims(observation.strip())

        if not isinstance(data["reasoning"], str) or not data["reasoning"].strip():
            raise EvaluatorError(f"Evaluator 'reasoning' must be a non-empty string. Raw: {raw}")
        data["reasoning"] = soften_retrieval_claims(data["reasoning"].strip())

        hypothesis = data.get("hypothesis", "")
        if not isinstance(hypothesis, str) or not hypothesis.strip():
            raise EvaluatorError(f"Evaluator 'hypothesis' must be a non-empty string. Raw: {raw}")
        data["hypothesis"] = soften_retrieval_claims(hypothesis.strip())

        evidence_summary = data.get("evidence_summary", observation)
        if not isinstance(evidence_summary, str) or not evidence_summary.strip():
            raise EvaluatorError(f"Evaluator 'evidence_summary' must be a non-empty string. Raw: {raw}")
        data["evidence_summary"] = soften_retrieval_claims(evidence_summary.strip())

        next_investigation = data.get("next_investigation")
        if data["continue"]:
            if not isinstance(next_investigation, str) or not next_investigation.strip():
                next_investigation = data.get("next_query")
            if not isinstance(next_investigation, str) or not next_investigation.strip():
                raise EvaluatorError(
                    f"Evaluator set continue=true but did not provide 'next_investigation'. Raw: {raw}"
                )
            data["next_investigation"] = soften_retrieval_claims(next_investigation.strip())
        else:
            data["next_investigation"] = None

        return data  # type: ignore[return-value]


def _categories_touched(
    investigation_history: list[HistoryEntry], new_documents: list[Document]
) -> set[str]:
    """Best-effort but deterministic set of categories already backed by evidence.

    Only the current step's documents are passed to `evaluate()` as structured
    `Document` objects — prior steps are summarized as prose. Coverage is
    still recovered reliably by combining the current step's exact categories
    with document ids appearing anywhere in the accumulated query/evidence/
    reasoning text, mapped back to a category via the dataset's
    "<PREFIX>-<number>" id convention (see `_ID_PREFIX_TO_CATEGORY`).
    """
    touched: set[str] = {doc.category for doc in new_documents}
    history_text = " ".join(
        f"{entry.get('query', '')} {entry.get('evidence_summary', '')} {entry.get('reasoning', '')}"
        for entry in investigation_history
    )
    for match in DOCUMENT_ID_PATTERN.finditer(history_text):
        category = ID_PREFIX_TO_CATEGORY.get(match.group(1).upper())
        if category:
            touched.add(category)
    return touched


def _category_coverage_lines(touched: set[str]) -> list[str]:
    """Render the category checklist the prompt asks the model to walk through."""
    lines = []
    for category in VALID_CATEGORIES:
        label = CATEGORY_LABELS[category]
        status = "explored" if category in touched else "NOT YET EXPLORED"
        lines.append(f"- {label}: {status}")
    return lines


def _build_user_prompt(
    proposal: str,
    investigation_history: list[HistoryEntry],
    new_documents: list[Document],
    known_missing_evidence: list[str],
) -> str:
    history_lines = [
        f"- Already tried: \"{entry['query']}\" | Found: {entry['evidence_summary']} | Reasoning: {entry['reasoning']}"
        for entry in investigation_history
    ] or ["(none yet — this is the first search)"]

    document_lines = [
        f"- [{doc.id}] ({doc.category}) {doc.title}: {doc.summary}"
        for doc in new_documents
    ] or ["(no documents found for this query)"]

    gap_lines = [f"- {gap}" for gap in known_missing_evidence] or ["(none noted yet)"]
    step_number = len(investigation_history) + 1

    touched = _categories_touched(investigation_history, new_documents)
    coverage_lines = _category_coverage_lines(touched)

    return (
        f"Proposal:\n{proposal}\n\n"
        f"This is search step {step_number}. Remember: stop only once the category "
        "checklist below is satisfied and the proposal's central question is answered "
        "— do not treat the step budget as a target to use up, and do not stop while a "
        "plausibly relevant category has never been touched.\n\n"
        "Investigation history so far:\n" + "\n".join(history_lines) + "\n\n"
        "Category coverage so far (inferred from evidence seen, not from intent):\n"
        + "\n".join(coverage_lines) + "\n\n"
        "Newly retrieved documents for this step:\n" + "\n".join(document_lines) + "\n\n"
        "Evidence gaps already noted:\n" + "\n".join(gap_lines)
    )
