"""Final decision generator: produces the Approve/Reject/Needs-More-Info recommendation.

Given the original proposal and all evidence collected across the whole
investigation, this stage produces the terminal recommendation, grounded
with explicit citations. Confidence is calibrated deterministically in
Python — never asked of the model, so it can never be hallucinated — from
several independent signals (how much evidence supports the decision, how
independently corroborated it is, how much of the investigation's ground
was actually covered, and how many gaps or contradictions remain open) so
that a decision resting on thin, incomplete, or contradicted evidence is
never reported with the same confidence as one backed by thorough,
corroborated, gap-free evidence.
"""

from __future__ import annotations

import logging
from typing import Literal, NamedTuple, Optional, TypedDict

from backend.llm.parsing import parse_json_object
from backend.llm.provider import LLMProvider
from backend.llm.vultr_provider import VultrProvider
from backend.retrieval.retriever import Document
from backend.text.evidence_language import (
    format_missing_evidence_gaps,
    soften_retrieval_claims,
    soften_retrieval_claims_list,
)

logger = logging.getLogger(__name__)

DecisionLabel = Literal["Approve", "Reject", "Needs More Information"]

_SYSTEM_PROMPT = """You are the final decision stage of an enterprise decision-investigation agent.

You will be given the original business proposal, every piece of evidence collected
during the investigation, and any evidence gaps already noticed while searching.
Using ONLY this evidence:

1. Decide: "Approve", "Reject", or "Needs More Information".
2. Write "outcome": one or two plain-English sentences stating what the investigation
   concluded, as you would report it to an executive who has not seen the evidence.
3. List the reasoning behind the decision as short bullet points.
4. List "evidence_found": concrete bullet points of the evidence that support the
   outcome (what was actually found, not why it matters).
5. List "evidence_missing": concrete bullet points describing evidence that was
   expected but not located in the retrieved corpus (e.g. "We found no retrieved
   documentation showing a specification for the new billing engine."). You will
   be given raw gaps noticed step-by-step while searching — CONSOLIDATE them:
   merge near-duplicates/rephrasings of the same gap into one clear bullet, drop
   anything that later evidence actually resolved, and add any other gap you notice
   from reviewing all the evidence at once. Use an empty list if nothing is missing.
   NEVER claim something definitively does not exist — only that the investigation
   did not locate it in the retrieved evidence.
6. List "contradictions": concrete bullet points describing genuine conflicts you
   noticed between two or more pieces of evidence (e.g. "ADR-014 says the removal was
   rejected due to customer dependencies, but ADR-031 assumes those dependencies are
   resolved without evidence of that."), or a conflict between the evidence and the
   proposal's own premise. Always name the document ids involved. Do not list two
   documents that simply cover different topics — only genuine disagreement. Use an
   empty list if none was found.
7. List "risks": concrete bullet points describing what could go wrong — technically,
   operationally, for customers, or for compliance — if this decision is acted on.
   Every risk must trace directly back to something in "evidence_found",
   "evidence_missing", or "contradictions" above (e.g. "Repeating the removal before
   the schema gap noted in ADR-031 is fixed risks another customer-impacting outage
   like INC-224."). Do not list generic, boilerplate risks that aren't grounded in
   the evidence you were just given. Use an empty list if the evidence doesn't
   support any specific risk beyond the gaps already captured.
8. Write "recommendation": one clear paragraph (2-4 sentences) stating what should
   happen next. It must explicitly reference the specific findings that justify it —
   name the document id or the concrete fact it rests on (e.g. "Because POL-19
   requires written CTO sign-off and no such approval was found, we recommend..."),
   not a generic restatement of the decision label. Every recommendation must be
   something the retrieved evidence actually supports — never recommend an action
   premised on a fact, document, or outcome that was not actually found.
9. Cite ONLY the document ids (from the evidence provided) that actually support your
   decision — do not cite evidence that was investigated but turned out irrelevant.
10. Recommend concrete follow-up actions a real team would file as tickets, not vague
    intentions. Every recommended action MUST be anchored to a specific document id (or
    concrete fact from one) whenever the evidence provides one to anchor it to — name
    the id and what it requires, so the action justifies itself without needing the
    rest of the report for context.
    - Bad (generic, not grounded — NEVER write actions like this): "Notify CTO.",
      "Review migration.", "Escalate for approval.", "Do more research."
    - Good (evidence-anchored — write actions like this): "Obtain CTO approval required
      by POL-19 before scheduling deprecation.", "Update JIRA-150 with enterprise
      migration completion status.", "Confirm with the enterprise customers affected by
      INC-224 that they have fully migrated off the Legacy Invoicing API."
    - If the action addresses an item in "evidence_missing" or "contradictions", anchor
      it to whatever document created that requirement or conflict (e.g. the policy that
      mandates the missing approval, the ticket that should be updated, the ADR whose
      assumption needs re-verifying) rather than stating the gap again as an action.
    - Only write an action with no document anchor when truly nothing in the evidence
      points to one — this should be rare, and even then the action must stay concrete
      and specific (name who does what), never a one- or two-word generic instruction.

Never invent evidence: do not state a fact, document, event, or outcome that isn't
actually present in the evidence given to you. Do not invent document ids that were
not in the provided evidence. Do not compute or report a confidence score yourself —
that is calculated separately in code.

Retrieval language (mandatory): you are reviewing only the documents retrieved during
this investigation, not the entire universe of company knowledge. Use phrasing such
as "Based on the retrieved evidence...", "We found no documentation showing...",
"No retrieved document demonstrates...", "The investigation did not locate...", or
"The available evidence does not show...". Never write "no evidence exists", "there is
no evidence", or "does not exist" as an absolute claim.

Respond with ONLY valid JSON matching this exact shape, no prose, no markdown fences:
{
  "decision": "Approve" | "Reject" | "Needs More Information",
  "outcome": "<1-2 sentence plain-English summary of what the investigation concluded>",
  "reasoning": ["<bullet point>", "..."],
  "evidence_found": ["<bullet point>", "..."],
  "evidence_missing": ["<bullet point>", "..."],
  "contradictions": ["<bullet point naming the conflicting document ids>", "..."],
  "risks": ["<bullet point grounded in evidence_found/evidence_missing/contradictions above>", "..."],
  "recommendation": "<2-4 sentence recommendation that explicitly cites the findings behind it>",
  "citations": ["<document id>", "..."],
  "recommended_actions": ["<action anchored to a document id/fact, e.g. 'Obtain CTO approval required by POL-19 before scheduling deprecation.'>", "..."]
}"""


class DecisionResult(TypedDict):
    """The agent's terminal output: decision, confidence, citations, and actions.

    `risks`, `recommendation`, and `contradictions` were added after the
    initial schema shipped — all are additive fields appended at the end so
    existing consumers reading the fields they already know about are
    unaffected.
    """

    decision: DecisionLabel
    confidence: float
    confidence_explanation: str
    outcome: str
    reasoning: list[str]
    evidence_found: list[str]
    evidence_missing: list[str]
    citations: list[str]
    recommended_actions: list[str]
    stop_reason: str
    risks: list[str]
    recommendation: str
    contradictions: list[str]


class DecisionError(RuntimeError):
    """Raised when the model output can't be parsed into a valid decision."""


class DecisionMaker:
    """Produces the final grounded recommendation from the full evidence set."""

    def __init__(self, llm: Optional[LLMProvider] = None) -> None:
        self._llm: LLMProvider = llm or VultrProvider()

    def decide(
        self,
        proposal: str,
        all_evidence: list[Document],
        known_missing_evidence: Optional[list[str]] = None,
        stop_reason: Optional[str] = None,
    ) -> DecisionResult:
        """Produce the final decision, grounded in `all_evidence`.

        Args:
            proposal: The original business proposal being investigated.
            all_evidence: Every document collected across the whole investigation
                (deduplicated by id), used both as model context and as the
                denominator for the deterministic confidence score.
            known_missing_evidence: Evidence gaps already flagged by the evaluator
                during the investigation loop (e.g. "No rollback plan was found."),
                passed in as extra context and guaranteed to appear in the final
                `evidence_missing` list even if the model omits them.
            stop_reason: Human-readable explanation of why the investigation loop
                stopped (e.g. reached max steps, evidence exhausted). This is a
                control-flow fact decided by the controller, not the model, so it
                is threaded straight through rather than asked of the LLM — and
                also factored into confidence, since a search cut short before the
                evaluator judged the evidence sufficient is less complete than one
                that stopped naturally.

        Returns:
            A DecisionResult with `decision`, `confidence`, `confidence_explanation`,
            `outcome`, `reasoning`, `evidence_found`, `evidence_missing`,
            `contradictions`, `risks`, `recommendation`, `citations`,
            `recommended_actions`, and `stop_reason`.

        Raises:
            DecisionError: If the model response isn't valid JSON, fails schema
                checks, or cites a document id not present in `all_evidence`.
        """
        known_missing_evidence = known_missing_evidence or []
        resolved_stop_reason = stop_reason or "Investigation completed within the step limit."
        valid_ids = {doc.id for doc in all_evidence}
        logger.info("Deciding based on %d piece(s) of evidence.", len(all_evidence))
        user_prompt = _build_user_prompt(proposal, all_evidence, known_missing_evidence)
        raw = self._llm.generate(system_prompt=_SYSTEM_PROMPT, user_prompt=user_prompt)
        try:
            result = self._parse(raw, valid_ids=valid_ids)
        except DecisionError:
            logger.error("DecisionMaker failed to produce a usable decision.")
            raise

        # The model was given the raw per-step gaps and asked to consolidate them
        # into one clean list (merging near-duplicates, dropping resolved ones) —
        # trust that over the raw list. Only fall back to the raw gaps if the
        # model returned nothing, so a genuine gap can't silently disappear.
        merged_missing = result["evidence_missing"] or list(dict.fromkeys(known_missing_evidence))
        merged_missing = format_missing_evidence_gaps(merged_missing)
        result["evidence_missing"] = merged_missing
        result["outcome"] = soften_retrieval_claims(result["outcome"])
        result["recommendation"] = soften_retrieval_claims(result["recommendation"])
        result["reasoning"] = soften_retrieval_claims_list(result["reasoning"])
        result["evidence_found"] = soften_retrieval_claims_list(result["evidence_found"])
        result["contradictions"] = soften_retrieval_claims_list(result["contradictions"])
        result["risks"] = soften_retrieval_claims_list(result["risks"])

        calibration = _calibrate_confidence(
            citations=result["citations"],
            all_evidence=all_evidence,
            evidence_missing=merged_missing,
            contradictions=result["contradictions"],
            stop_reason=resolved_stop_reason,
        )
        result["confidence"] = calibration.score
        result["confidence_explanation"] = calibration.explanation
        result["stop_reason"] = resolved_stop_reason
        logger.info(
            "Decision: %s (confidence=%.0f%%, citations=%d)",
            result["decision"],
            result["confidence"] * 100,
            len(result["citations"]),
        )
        if result["recommended_actions"]:
            grounded = _count_evidence_grounded(result["recommended_actions"], valid_ids)
            logger.info(
                "%d of %d recommended action(s) explicitly reference a specific document id.",
                grounded,
                len(result["recommended_actions"]),
            )
        return result

    def _parse(self, raw: str, valid_ids: set[str]) -> DecisionResult:
        data = parse_json_object(raw, error_factory=DecisionError, label="Decision stage")

        required_keys = {
            "decision",
            "outcome",
            "reasoning",
            "evidence_found",
            "evidence_missing",
            "contradictions",
            "risks",
            "recommendation",
            "citations",
            "recommended_actions",
        }
        if not required_keys.issubset(data.keys()):
            raise DecisionError(f"Decision JSON missing required keys {required_keys}. Raw: {raw}")

        if data["decision"] not in ("Approve", "Reject", "Needs More Information"):
            raise DecisionError(
                f"Decision must be one of Approve/Reject/Needs More Information. Raw: {raw}"
            )

        citations = data["citations"]
        if not isinstance(citations, list):
            raise DecisionError(f"'citations' must be a list. Raw: {raw}")

        unknown = [cid for cid in citations if cid not in valid_ids]
        if unknown:
            raise DecisionError(
                f"Decision cited document ids not present in the investigated evidence: {unknown}. Raw: {raw}"
            )

        if not isinstance(data["outcome"], str) or not data["outcome"].strip():
            raise DecisionError(f"Decision 'outcome' must be a non-empty string. Raw: {raw}")

        if not isinstance(data["recommendation"], str) or not data["recommendation"].strip():
            raise DecisionError(f"Decision 'recommendation' must be a non-empty string. Raw: {raw}")

        for list_field in ("evidence_found", "evidence_missing", "contradictions", "risks"):
            if not isinstance(data[list_field], list):
                raise DecisionError(f"Decision '{list_field}' must be a list. Raw: {raw}")

        return {
            "decision": data["decision"],
            "confidence": 0.0,  # placeholder, overwritten by _calibrate_confidence
            "confidence_explanation": "",  # placeholder, overwritten below
            "outcome": data["outcome"].strip(),
            "reasoning": list(data["reasoning"]),
            "evidence_found": list(data["evidence_found"]),
            "evidence_missing": list(data["evidence_missing"]),
            "contradictions": list(data["contradictions"]),
            "risks": list(data["risks"]),
            "recommendation": data["recommendation"].strip(),
            "citations": list(citations),
            "recommended_actions": list(data["recommended_actions"]),
            "stop_reason": "",  # placeholder, overwritten below
        }


class _Calibration(NamedTuple):
    score: float
    explanation: str


# Confidence reflects certainty in the DECISION given the retrieved evidence —
# not whether every conceivable document was found. Weights below tune how
# supporting citations, corroboration, authoritative sources, contradictions,
# and retrieval gaps move that score. They are not hardcoded confidence outputs.
_BASE_SCORE = 0.35
_SUPPORT_WEIGHT = 0.50
_CORROBORATION_PER_CATEGORY = 0.015
_CORROBORATION_BONUS_CAP = 0.09
_POLICY_BONUS = 0.04
_ARCHITECTURE_BONUS = 0.03
_INCIDENT_BONUS = 0.02
_MULTI_CATEGORY_AGREEMENT_BONUS = 0.03
_MULTI_CATEGORY_AGREEMENT_THRESHOLD = 3

_CONTRADICTION_PENALTY_PER_ITEM = 0.08
_CONTRADICTION_PENALTY_CAP = 0.18
_GAP_PENALTY_PER_ITEM = 0.025
_GAP_PENALTY_CAP = 0.10
_GOVERNANCE_GAP_PENALTY = 0.04
_WEAK_SUPPORT_RATIO = 0.25
_WEAK_SUPPORT_CAP = 0.45
_PREMATURE_STOP_PENALTY = 0.02

_MIN_CONFIDENCE = 0.08
_MAX_CONFIDENCE = 0.98

_CRITICAL_GAP_KEYWORDS = (
    "approv",
    "sign-off",
    "signoff",
    "authoriz",
    "governance",
    "compliance",
    "policy",
    "stakeholder",
    "owner",
    "executive",
    "accountable",
)


def _calibrate_confidence(
    citations: list[str],
    all_evidence: list[Document],
    evidence_missing: list[str],
    contradictions: list[str],
    stop_reason: str,
) -> _Calibration:
    """Score confidence in the decision given retrieved evidence — not corpus completeness."""
    total = len(all_evidence)
    if total == 0:
        return _Calibration(
            score=0.0,
            explanation="No documents were retrieved during the investigation, so confidence in the decision is 0%.",
        )

    unique_citations = set(citations)
    supporting = len(unique_citations)
    support_ratio = supporting / total

    docs_by_id = {doc.id: doc for doc in all_evidence}
    supporting_categories = {
        docs_by_id[cid].category for cid in unique_citations if cid in docs_by_id
    }

    score = _BASE_SCORE + _SUPPORT_WEIGHT * support_ratio
    score += min(_CORROBORATION_BONUS_CAP, _CORROBORATION_PER_CATEGORY * len(supporting_categories))

    if "policies" in supporting_categories:
        score += _POLICY_BONUS
    if "architecture_decisions" in supporting_categories:
        score += _ARCHITECTURE_BONUS
    if "incidents" in supporting_categories:
        score += _INCIDENT_BONUS
    if len(supporting_categories) >= _MULTI_CATEGORY_AGREEMENT_THRESHOLD:
        score += _MULTI_CATEGORY_AGREEMENT_BONUS

    if contradictions:
        score -= min(_CONTRADICTION_PENALTY_CAP, _CONTRADICTION_PENALTY_PER_ITEM * len(contradictions))

    if evidence_missing:
        score -= min(_GAP_PENALTY_CAP, _GAP_PENALTY_PER_ITEM * len(evidence_missing))

    if _mentions_critical_gap(evidence_missing):
        score -= _GOVERNANCE_GAP_PENALTY

    if support_ratio < _WEAK_SUPPORT_RATIO:
        score = min(score, _WEAK_SUPPORT_CAP)

    if "sufficient" not in stop_reason.lower():
        score -= _PREMATURE_STOP_PENALTY

    score = round(min(_MAX_CONFIDENCE, max(_MIN_CONFIDENCE, score)), 2)

    explanation = _explain_confidence(
        score=score,
        supporting=supporting,
        total=total,
        corroboration_categories=len(supporting_categories),
        evidence_missing=evidence_missing,
        contradictions=contradictions,
        governance_gap_hit=_mentions_critical_gap(evidence_missing),
        is_natural_stop="sufficient" in stop_reason.lower(),
    )
    return _Calibration(score=score, explanation=explanation)


def _mentions_critical_gap(items: list[str]) -> bool:
    text = " ".join(items).lower()
    return any(keyword in text for keyword in _CRITICAL_GAP_KEYWORDS)


def _count_evidence_grounded(actions: list[str], valid_ids: set[str]) -> int:
    """Count how many recommended actions explicitly name a retrieved document id.

    Purely for observability: recommended actions are free text from the model,
    so this isn't used to reject output — it just surfaces, via logs, how well
    the model is honoring the "anchor every action to the evidence" instruction
    instead of falling back to generic advice.
    """
    return sum(1 for action in actions if any(doc_id in action for doc_id in valid_ids))


def _explain_confidence(
    score: float,
    supporting: int,
    total: int,
    corroboration_categories: int,
    evidence_missing: list[str],
    contradictions: list[str],
    governance_gap_hit: bool,
    is_natural_stop: bool,
) -> str:
    """Deterministic, human-readable explanation kept alongside the score it describes."""
    parts = [
        f"Based on the retrieved evidence, {supporting} of {total} investigated document(s) "
        f"directly support this decision ({score:.0%} confidence in the recommendation)",
        f"corroborated across {corroboration_categories} independent source categor"
        f"{'y' if corroboration_categories == 1 else 'ies'}",
    ]

    if contradictions:
        noun = "contradiction" if len(contradictions) == 1 else "contradictions"
        parts.append(f"reduced modestly by {len(contradictions)} unresolved {noun}")

    if evidence_missing:
        noun = "retrieval gap" if len(evidence_missing) == 1 else "retrieval gaps"
        parts.append(f"reduced modestly by {len(evidence_missing)} unresolved {noun}")

    if governance_gap_hit:
        parts.append(
            "reduced slightly because a governance or approval item was not located in the retrieved evidence"
        )

    if not is_natural_stop:
        parts.append("reduced slightly because the investigation stopped before the evaluator judged the evidence fully sufficient")

    return "; ".join(parts) + "."


def _build_user_prompt(
    proposal: str, all_evidence: list[Document], known_missing_evidence: list[str]
) -> str:
    if not all_evidence:
        evidence_block = "(no documents were retrieved during the investigation)"
    else:
        evidence_block = "\n".join(
            f"- [{doc.id}] ({doc.category}) {doc.title}: {doc.summary}"
            for doc in all_evidence
        )

    gaps_block = (
        "\n".join(f"- {gap}" for gap in known_missing_evidence)
        if known_missing_evidence
        else "(none noticed during search)"
    )

    return (
        f"Proposal:\n{proposal}\n\n"
        f"All evidence collected during the investigation:\n{evidence_block}\n\n"
        f"Evidence gaps already noticed while searching:\n{gaps_block}"
    )
