"""Investigation planner: turns a proposal into a structured investigation plan.

This stage never touches the document store — it only decides *what* to
look for (which document categories, and why). Retrieval and evaluation are
handled by later stages of the agent loop.
"""

from __future__ import annotations

import logging
from typing import Optional, TypedDict

from backend.constants import VALID_CATEGORIES
from backend.llm.parsing import parse_json_object
from backend.llm.provider import LLMProvider
from backend.llm.vultr_provider import VultrProvider

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are the planning stage of an enterprise decision-investigation agent.

Given a business proposal, produce a JSON investigation plan naming which internal
document categories should be checked, why, and the exact search query to run for
each. Do not evaluate or answer the proposal itself — only plan the investigation.
Do not invent categories.

Valid categories (use these exact strings for "check"): {categories}

Tailor the plan to THIS specific proposal — do not default to listing every category
out of habit or thoroughness. For each candidate category, ask yourself: "would this
exact proposal plausibly have relevant evidence here?" Only include a category if you
have a concrete, proposal-specific reason it could hold evidence bearing on this
decision. A narrow proposal (e.g. a small internal tooling tweak) might only justify
2-3 categories; a proposal with broad technical, customer, and governance impact might
justify 5-6. There is no fixed or "safe default" number — let the proposal's actual
scope and stakes decide, and leave out any category that has no genuine bearing on
this particular decision. Never include a category "just in case."

Order "investigation_plan" by priority for THIS proposal: put whichever category is
most likely to hold the decision-critical evidence first (id 1), and steadily less
critical categories after it. Reason about which category would most directly answer
"should this specific proposal be approved?" and lead with that one — the
investigation may stop as soon as enough evidence is found, so ordering by relevance
to this proposal (not by category name or a fixed checklist order) determines how
quickly a well-supported decision can be reached.

Write each "search_query" the way a skilled human investigator would type it into an
internal search bar — short, specific, and keyword-driven (roughly 3-8 words), naming
the proposal's subject plus that category's angle on it. Do not write a full sentence
or restate the whole proposal.
  Good:  "Architecture decisions about Legacy Invoicing API"
  Good:  "Incidents related to invoicing API deprecation"
  Bad:   "Understand the architectural rationale for building a new billing engine and whether it can fully replace the legacy invoicing system"

Respond with ONLY valid JSON matching this exact shape, no prose, no markdown fences:
{{
  "goal": "<one sentence restating what decision is being investigated>",
  "investigation_plan": [
    {{"id": 1, "check": "<category>", "reason": "<why this category specifically matters for THIS proposal>", "search_query": "<short, human-style search query>"}}
  ]
}}""".format(categories=", ".join(VALID_CATEGORIES))


class PlanStep(TypedDict):
    """A single entry in the investigation plan."""

    id: int
    check: str
    reason: str
    search_query: str


class InvestigationPlan(TypedDict):
    """The planner's full output: a goal plus an ordered list of steps."""

    goal: str
    investigation_plan: list[PlanStep]


class PlannerError(RuntimeError):
    """Raised when the model output can't be parsed into a valid investigation plan."""


class Planner:
    """Produces an investigation plan for a proposal via an LLMProvider."""

    def __init__(self, llm: Optional[LLMProvider] = None) -> None:
        self._llm: LLMProvider = llm or VultrProvider()

    def plan(self, proposal: str) -> InvestigationPlan:
        """Turn a raw proposal into a structured investigation plan.

        Args:
            proposal: The free-text business proposal to investigate.

        Returns:
            An InvestigationPlan with a `goal` and ordered `investigation_plan` steps.

        Raises:
            PlannerError: If the model response isn't valid JSON or fails schema checks.
        """
        logger.info("Planning investigation for proposal: %.120s", proposal)
        raw = self._llm.generate(system_prompt=_SYSTEM_PROMPT, user_prompt=proposal)
        try:
            plan = self._parse(raw)
        except PlannerError:
            logger.error("Planner failed to produce a usable investigation plan.")
            raise
        logger.info(
            "Plan produced: %d step(s), categories=%s",
            len(plan["investigation_plan"]),
            [step["check"] for step in plan["investigation_plan"]],
        )
        return plan

    def _parse(self, raw: str) -> InvestigationPlan:
        data = parse_json_object(raw, error_factory=PlannerError, label="Planner")

        if "goal" not in data or "investigation_plan" not in data:
            raise PlannerError(f"Planner JSON missing required keys ('goal', 'investigation_plan'). Raw: {raw}")

        steps = data["investigation_plan"]
        if not isinstance(steps, list) or not steps:
            raise PlannerError(f"Planner 'investigation_plan' must be a non-empty list. Raw: {raw}")

        seen_categories: set[str] = set()
        for step in steps:
            check = step.get("check") if isinstance(step, dict) else None
            if check not in VALID_CATEGORIES:
                raise PlannerError(
                    f"Planner used an invalid category '{check}'. "
                    f"Must be one of: {', '.join(VALID_CATEGORIES)}"
                )

            # Each relevant category should appear at most once — a repeat means the
            # plan isn't actually scoped to distinct, deliberately-chosen categories.
            if check in seen_categories:
                raise PlannerError(
                    f"Planner listed category '{check}' more than once in the same plan. Raw: {raw}"
                )
            seen_categories.add(check)

            search_query = step.get("search_query") if isinstance(step, dict) else None
            if not isinstance(search_query, str) or not search_query.strip():
                raise PlannerError(
                    f"Planner step for category '{check}' is missing a non-empty 'search_query'. Raw: {raw}"
                )

        return data  # type: ignore[return-value]
