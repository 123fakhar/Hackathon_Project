"""Action tool: creates a ticket artifact from the final decision.

Pure and deterministic — no LLM call happens here. Everything written to the
ticket is either passed straight through from the (already-validated)
`DecisionResult`, or derived from it with plain, auditable rules (e.g. the
recommended owner is inferred from which category of *actual citations*
backs the decision most). Nothing here is invented: if a field can't be
derived from `decision`/`proposal`, it falls back to an explicit
"unavailable" placeholder rather than guessing.

Drop-in compatible with how `Controller` currently builds a ticket: same
inputs (`proposal`, `decision`), same `TicketResult` shape, same
`outputs/ticket_<id>.json` artifact convention — so wiring this in only
means swapping the call site, no signature changes needed anywhere else.
"""

from __future__ import annotations

import json
import logging
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, TypedDict

from backend.agent.decision import DecisionResult
from backend.config import settings
from backend.constants import CATEGORY_OWNERS, ID_PREFIX_TO_CATEGORY, UNASSIGNED_OWNER

logger = logging.getLogger(__name__)


class TicketResult(TypedDict):
    """Metadata about the ticket artifact created for a final decision."""

    tool: str
    status: str
    artifact: str
    ticket_id: str


def create_ticket(
    proposal: str,
    decision: DecisionResult,
    outputs_dir: Optional[Path] = None,
) -> TicketResult:
    """Write a formatted JSON ticket artifact summarizing the final decision.

    Args:
        proposal: The original business proposal that was investigated.
        decision: The DecisionMaker's final, already-validated output.
        outputs_dir: Where to write the ticket file. Defaults to
            `settings.outputs_dir`.

    Returns:
        A TicketResult describing the artifact that was created.
    """
    target_dir = outputs_dir or settings.outputs_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    ticket_id = uuid.uuid4().hex[:8]
    artifact_path = target_dir / f"ticket_{ticket_id}.json"

    ticket_payload = {
        "ticket_id": ticket_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "proposal": proposal,
        "decision": decision["decision"],
        "confidence": decision["confidence"],
        "evidence_summary": decision["evidence_found"],
        "missing_evidence": decision["evidence_missing"],
        "recommended_owner": _recommend_owner(decision["citations"]),
        "follow_up_actions": decision["recommended_actions"],
        "source_citations": decision["citations"],
        # Supplementary context beyond the required fields — kept because it's
        # already produced, already grounded, and useful to whoever picks up
        # the ticket, without displacing any of the fields above.
        "outcome": decision["outcome"],
        "confidence_explanation": decision["confidence_explanation"],
        "risks": decision.get("risks", []),
        "recommendation": decision.get("recommendation", ""),
        "reasoning": decision["reasoning"],
        "stop_reason": decision["stop_reason"],
    }

    artifact_path.write_text(json.dumps(ticket_payload, indent=2), encoding="utf-8")
    logger.info("Ticket created: %s (decision=%s)", ticket_id, decision["decision"])

    return {
        "tool": "create_ticket",
        "status": "success",
        "artifact": artifact_path.name,
        "ticket_id": ticket_id,
    }


def _recommend_owner(citations: list[str]) -> str:
    """Suggest which team should own follow-up, from the categories cited.

    Maps each cited document id to its category via the id's prefix, then
    recommends whichever team owns the category backing the most citations —
    i.e. the type of evidence the decision leans on most heavily. Falls back
    to an explicit "unassigned" placeholder rather than guessing a name when
    there's nothing to infer from.
    """
    categories = [
        category
        for category in (_category_from_citation(citation_id) for citation_id in citations)
        if category is not None
    ]
    if not categories:
        return UNASSIGNED_OWNER

    top_category, _ = Counter(categories).most_common(1)[0]
    return CATEGORY_OWNERS.get(top_category, UNASSIGNED_OWNER)


def _category_from_citation(citation_id: str) -> Optional[str]:
    prefix = citation_id.split("-", 1)[0].upper()
    return ID_PREFIX_TO_CATEGORY.get(prefix)
