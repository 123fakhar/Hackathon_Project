"""Action tool: writes a human-readable Markdown memo summarizing the decision.

Produces an enterprise-style memo (Executive Summary, Decision, Why, Evidence
Used, Missing Information, Business Risks, Recommended Actions, Sources) as a
companion to the JSON ticket artifact, so the investigation's outcome is
something a human can read directly, not just machine JSON. The memo is
assembled deterministically from the already-computed DecisionResult and
evidence list — no additional LLM call is made here, so nothing here can
introduce a fact that DecisionMaker didn't already produce.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional, TypedDict

from backend.agent.decision import DecisionResult
from backend.config import settings
from backend.retrieval.retriever import Document

logger = logging.getLogger(__name__)


class MemoResult(TypedDict):
    """Metadata about the memo artifact created for a final decision.

    Mirrors `backend.tools.ticket_tool.TicketResult`'s shape, since both are
    action tools invoked the same way from `Controller` after a decision.
    """

    tool: str
    status: str
    artifact: str


def create_memo(
    proposal: str,
    decision: DecisionResult,
    evidence: list[Document],
    ticket_id: str,
    outputs_dir: Optional[Path] = None,
) -> MemoResult:
    """Write a Markdown memo summarizing the investigation.

    Args:
        proposal: The original business proposal that was investigated.
        decision: The final DecisionResult produced after the decision was made.
        evidence: All documents collected during the investigation, used to
            resolve `decision["citations"]` into readable titles for the
            "Sources" section.
        ticket_id: The id of the companion ticket artifact (see
            `backend.tools.ticket_tool.create_ticket`), so the memo and
            ticket stay paired: "ticket_<ticket_id>.json" / "memo_<ticket_id>.md".
        outputs_dir: Directory to write the memo into. Defaults to
            `settings.outputs_dir`. Created if missing.

    Returns:
        A MemoResult describing the artifact that was created.
    """
    target_dir = outputs_dir or settings.outputs_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    memo_path = target_dir / f"memo_{ticket_id}.md"
    memo_path.write_text(_render_memo(proposal, decision, evidence), encoding="utf-8")
    logger.info("Memo written: %s", memo_path.name)

    return {"tool": "create_memo", "status": "success", "artifact": memo_path.name}


def _render_memo(proposal: str, decision: DecisionResult, evidence: list[Document]) -> str:
    """Build the memo's Markdown content, one section per required heading."""
    confidence_pct = round(decision["confidence"] * 100)

    lines: list[str] = [
        "# DecisionForge Investigation Memo",
        "",
        f'**Proposal:** {proposal}',
        "",
        "## Executive Summary",
        decision["outcome"],
        "",
        "## Decision",
        f"**{decision['decision']}** (Confidence: {confidence_pct}%)",
        "",
        decision["confidence_explanation"],
        "",
        f"*Investigation status: {decision['stop_reason']}*",
        "",
        "## Why",
    ]
    lines.extend(_bullets(decision["reasoning"], "No specific reasoning was recorded."))

    lines.extend(["", "## Evidence Used"])
    lines.extend(
        _bullets(
            decision["evidence_found"],
            "Based on the retrieved evidence, no supporting documentation was identified.",
        )
    )

    lines.extend(["", "## Missing Information"])
    lines.extend(
        _bullets(
            decision["evidence_missing"],
            "The investigation did not locate any additional missing evidence beyond what supports the decision.",
        )
    )

    lines.extend(["", "## Business Risks"])
    lines.extend(_bullets(decision.get("risks", []), "No material risks beyond the gaps above were identified."))

    lines.extend(["", "## Recommended Actions"])
    recommendation = decision.get("recommendation", "").strip()
    if recommendation:
        lines.extend([recommendation, ""])
    lines.extend(_bullets(decision["recommended_actions"], "No further action recommended."))

    lines.extend(["", "## Sources"])
    lines.extend(_source_lines(decision["citations"], evidence))

    return "\n".join(lines) + "\n"


def _bullets(items: list[str], empty_message: str) -> list[str]:
    """Render `items` as Markdown bullets, or a single fallback line if empty."""
    if not items:
        return [f"- {empty_message}"]
    return [f"- {item}" for item in items]


def _source_lines(citations: list[str], evidence: list[Document]) -> list[str]:
    """Render the cited document ids as a readable source list.

    Resolves each citation to its title/category when the document is
    available in `evidence`; falls back to the bare id otherwise, so a
    citation is never silently dropped just because it couldn't be resolved.
    """
    if not citations:
        return ["- No documents were cited in support of this decision."]

    evidence_by_id = {doc.id: doc for doc in evidence}
    lines = []
    for citation_id in citations:
        doc = evidence_by_id.get(citation_id)
        if doc:
            lines.append(f"- **{doc.id}** ({doc.category}) \u2014 {doc.title}")
        else:
            lines.append(f"- **{citation_id}**")
    return lines
