"""Investigation controller: orchestrates the full agent loop end-to-end.

Wires the planner, retriever, evaluator, and decision stages into the
plan -> iterative retrieve/evaluate -> decide -> act loop, then creates the
ticket and memo artifacts from the final decision. This is the single entry
point the API layer calls to run an investigation.

`run_stream` is the actual implementation, yielding one named progress event
per meaningful moment in the investigation — plan_created, retrieval_started,
evidence_found, evaluator_update, retrieval_requested, decision_ready,
ticket_created, memo_created, completed — so the API layer can relay them
over SSE and the frontend can render the investigation live without polling.
`run` is a thin synchronous wrapper around it for callers that only want the
final result.

Planner, retriever, evaluator, and decision maker are assumed to already
exist and are injected in, not implemented here.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Generator, Literal, Optional, TypedDict

from backend.agent.decision import DecisionMaker, DecisionResult
from backend.agent.evaluator import Evaluator, HistoryEntry
from backend.agent.planner import InvestigationPlan, Planner
from backend.config import settings
from backend.errors import InvestigationStageError
from backend.graph.investigation_graph import InvestigationGraph, InvestigationGraphBuilder
from backend.retrieval.retriever import Document, Retriever
from backend.tools.memo_tool import MemoResult, create_memo
from backend.tools.ticket_tool import TicketResult, create_ticket

logger = logging.getLogger(__name__)

# How many consecutive steps may return zero new evidence before the loop gives
# up on its own — following the evaluator's `continue: true` forever would just
# repeat rephrasings of an already-exhausted search. This is enforced here in
# code rather than trusted to the model, matching how confidence is computed.
_MAX_UNPRODUCTIVE_STEPS = 2

# Human-readable explanations for why the investigation loop stopped, keyed by
# the internal stop code. Surfaced in the final decision so the report can
# explain *why* the investigation ended instead of just that it hit
# "Needs More Info".
_STOP_REASON_LABELS = {
    "evidence_sufficient": "The evaluator determined the collected evidence was sufficient to reach a decision.",
    "no_new_evidence": (
        f"Stopped early after {_MAX_UNPRODUCTIVE_STEPS} consecutive searches returned no new evidence."
    ),
    "repeated_search": "Stopped early because the next proposed search would repeat a query already tried.",
    "plan_exhausted": "All planned searches completed and the evaluator had no further leads.",
    "max_steps_reached": "Stopped after reaching the maximum number of investigation steps.",
}


@dataclass
class StepRecord:
    """A single executed step of the investigation loop, kept for the result trail."""

    step_number: int
    query: str
    category: Optional[str]
    documents_found: list[Document]
    observation: str
    reasoning: str
    hypothesis: str
    next_investigation: Optional[str]
    evidence_summary: str
    missing_evidence: list[str]
    continued: bool


EventName = Literal[
    "plan_created",
    "retrieval_started",
    "evidence_found",
    "evaluator_update",
    "retrieval_requested",
    "graph_update",
    "decision_ready",
    "ticket_created",
    "memo_created",
    "completed",
    # Not emitted by the Controller itself — reserved for the API layer
    # (backend/main.py) to report an upstream failure mid-stream, once the
    # response has already started and an HTTP status code can't change.
    "error",
]


class InvestigationEvent(TypedDict):
    """One named progress event yielded by `run_stream` as an investigation proceeds.

    `step` is only meaningful for the per-retrieval-round events
    (retrieval_started, evidence_found, evaluator_update, retrieval_requested);
    events that happen once per investigation omit it. `data` holds exactly
    the intermediate result already produced at that moment — nothing is
    computed solely for streaming purposes.
    """

    event: EventName
    step: Optional[int]
    data: dict[str, Any]


@dataclass
class _LoopResult:
    """Aggregate outcome of `_investigate_stream`, returned once the loop ends."""

    steps: list[StepRecord]
    all_evidence: list[Document]
    missing_evidence: list[str]
    stop_reason_code: str


class InvestigationSummary(TypedDict):
    """Compact end-of-run stats, separate from the full narrative in `decision`."""

    searches_performed: int
    documents_retrieved: int
    evidence_used: int
    missing_evidence: list[str]
    decision: str
    confidence: float


class InvestigationResult(TypedDict):
    """The full output of running an investigation end-to-end."""

    proposal: str
    plan: InvestigationPlan
    steps: list[StepRecord]
    decision: DecisionResult
    ticket: TicketResult
    memo: MemoResult
    summary: InvestigationSummary
    graph: InvestigationGraph


class Controller:
    """Orchestrates a full investigation: plan -> retrieve/evaluate loop -> decide -> act."""

    def __init__(
        self,
        planner: Planner,
        retriever: Retriever,
        evaluator: Evaluator,
        decision_maker: DecisionMaker,
        max_steps: Optional[int] = None,
        outputs_dir: Optional[Path] = None,
    ) -> None:
        self._planner = planner
        self._retriever = retriever
        self._evaluator = evaluator
        self._decision_maker = decision_maker
        self._max_steps = max_steps or settings.max_investigation_steps
        self._outputs_dir = outputs_dir or settings.outputs_dir

    def run(self, proposal: str) -> InvestigationResult:
        """Run the full plan -> investigate -> decide -> act loop for a proposal.

        Thin synchronous wrapper around `run_stream`: it drains the stream and
        returns the payload of the final "completed" event, so callers that
        don't care about intermediate progress (e.g. tests, scripts) still get
        the exact same result they always did, with no duplicated control flow.

        Args:
            proposal: The free-text business proposal to investigate.

        Returns:
            An InvestigationResult containing the plan, every step taken, the
            final decision, and the metadata of the ticket/memo created.
        """
        for event in self.run_stream(proposal):
            if event["event"] == "completed":
                return event["data"]["result"]
        raise RuntimeError("Investigation stream ended without producing a result.")

    def run_stream(self, proposal: str) -> Generator[InvestigationEvent, None, None]:
        """Run the full investigation loop, yielding one named event per meaningful moment.

        This is the single source of truth for the agent loop — `run` simply
        consumes this generator. The final event is always
        `{"event": "completed", "step": None, "data": {"result": <InvestigationResult>}}`.

        Events streamed, in order (retrieval_started..retrieval_requested repeat
        once per retrieval round until the evaluator is satisfied or a stop
        condition is hit): "plan_created", "retrieval_started", "evidence_found",
        "evaluator_update", "retrieval_requested", "decision_ready",
        "ticket_created", "memo_created", "completed".
        """
        logger.info("Investigation started for proposal: %.120s", proposal)

        graph_builder = InvestigationGraphBuilder(proposal)
        plan = _run_stage("planner", lambda: self._planner.plan(proposal))
        graph_builder.on_plan_created(plan)
        yield {"event": "plan_created", "step": None, "data": {"proposal": proposal, "plan": plan}}
        yield _graph_event(graph_builder, step=None)

        loop_result = yield from self._investigate_stream(proposal, plan, graph_builder)
        stop_reason = _STOP_REASON_LABELS.get(loop_result.stop_reason_code, loop_result.stop_reason_code)
        logger.info(
            "Investigation loop finished after %d step(s): %s",
            len(loop_result.steps),
            stop_reason,
        )

        decision = _run_stage(
            "decision",
            lambda: self._decision_maker.decide(
                proposal,
                loop_result.all_evidence,
                known_missing_evidence=loop_result.missing_evidence,
                stop_reason=stop_reason,
            ),
        )
        yield {"event": "decision_ready", "step": None, "data": {"decision": decision}}
        graph_builder.on_decision_ready(decision)
        yield _graph_event(graph_builder, step=None)

        ticket = _run_stage(
            "ticket",
            lambda: create_ticket(proposal, decision, outputs_dir=self._outputs_dir),
        )
        yield {"event": "ticket_created", "step": None, "data": {"ticket": ticket}}

        memo = _run_stage(
            "memo",
            lambda: create_memo(
                proposal,
                decision,
                evidence=loop_result.all_evidence,
                ticket_id=ticket["ticket_id"],
                outputs_dir=self._outputs_dir,
            ),
        )
        yield {"event": "memo_created", "step": None, "data": {"memo": memo}}

        summary: InvestigationSummary = {
            "searches_performed": len(loop_result.steps),
            "documents_retrieved": len(loop_result.all_evidence),
            "evidence_used": len(set(decision["citations"])),
            "missing_evidence": decision["evidence_missing"],
            "decision": decision["decision"],
            "confidence": decision["confidence"],
        }

        result: InvestigationResult = {
            "proposal": proposal,
            "plan": plan,
            "steps": loop_result.steps,
            "decision": decision,
            "ticket": ticket,
            "memo": memo,
            "summary": summary,
            "graph": graph_builder.build(),
        }

        logger.info("Investigation complete: ticket=%s memo=%s", ticket["artifact"], memo["artifact"])
        yield {"event": "completed", "step": None, "data": {"result": result}}

    def _investigate_stream(
        self,
        proposal: str,
        plan: InvestigationPlan,
        graph_builder: InvestigationGraphBuilder,
    ) -> Generator[InvestigationEvent, None, _LoopResult]:
        """Retrieve then evaluate, repeating while the evaluator requests it.

        Each planned category from `plan` seeds the next query until the
        evaluator starts driving its own `next_query` — at that point the
        evaluator's choice takes over completely, which is what makes the
        retrieval path branch dynamically instead of following a fixed
        sequence. The loop always stops at `self._max_steps`, regardless of
        what the evaluator requests.

        Two deterministic safety nets sit on top of the evaluator's own
        judgment, so the loop can't be talked into spinning forever: it will
        not re-run a query it has already tried (adaptive retrieval), and it
        gives up early once several steps in a row surface no new evidence
        (early stop on a knowledge gap) instead of grinding to `max_steps`.

        Yields "retrieval_started", "evidence_found", and "evaluator_update"
        per step taken, plus a "retrieval_requested" event immediately before
        any step whose query came from the evaluator's own `next_query`
        (i.e. every step after the first, in practice) rather than from the
        plan — so the client can tell "the evaluator asked for another look"
        apart from "the plan's next category is being checked." No
        "retrieval_requested" is emitted for a request that never actually
        gets retried (e.g. the loop stopping early or running out of steps):
        it fires only once the next retrieval is genuinely about to happen.
        The aggregate outcome is returned (not yielded) as a `_LoopResult`
        once the loop ends, so `run_stream` can retrieve it via `yield from`
        without a sentinel event mixed into the regular progress stream.
        """
        steps: list[StepRecord] = []
        history: list[HistoryEntry] = []
        all_evidence: list[Document] = []
        seen_ids: set[str] = set()
        tried_queries: set[str] = set()
        missing_evidence: list[str] = []
        stop_reason = "max_steps_reached"
        consecutive_unproductive = 0

        pending_plan_steps = list(plan["investigation_plan"])
        next_query: Optional[str] = None
        next_category: Optional[str] = None

        for step_number in range(1, self._max_steps + 1):
            if next_query is not None:
                yield {
                    "event": "retrieval_requested",
                    "step": step_number,
                    "data": {"next_query": next_query, "category": next_category},
                }
                query, category = next_query, next_category
            elif pending_plan_steps:
                plan_step = pending_plan_steps.pop(0)
                category = plan_step["check"]
                query = plan_step["search_query"]
            else:
                stop_reason = "plan_exhausted"
                break

            normalized_query = _normalize_query(query)
            if normalized_query in tried_queries:
                # Adaptive retrieval: the evaluator (or plan) proposed a search
                # we've already run — don't waste a step repeating it.
                stop_reason = "repeated_search"
                break
            tried_queries.add(normalized_query)

            logger.info("Step %d: searching %s for %r", step_number, category or "(any category)", query)
            graph_builder.on_retrieval_started(step_number, query, category)
            yield {
                "event": "retrieval_started",
                "step": step_number,
                "data": {"query": query, "category": category},
            }
            yield _graph_event(graph_builder, step=step_number)

            documents_found = _run_stage(
                "retriever",
                lambda: self._retriever.search(
                    query=query,
                    category=category,
                    seen_ids=seen_ids,
                ),
            )
            new_documents = [doc for doc in documents_found if doc.id not in seen_ids]
            for doc in new_documents:
                seen_ids.add(doc.id)
                all_evidence.append(doc)

            graph_builder.on_evidence_found(step_number, documents_found)
            yield {
                "event": "evidence_found",
                "step": step_number,
                "data": {
                    "query": query,
                    "category": category,
                    "documents_found": documents_found,
                    "new_documents_count": len(new_documents),
                },
            }
            yield _graph_event(graph_builder, step=step_number)

            evaluation = _run_stage(
                "evaluator",
                lambda: self._evaluator.evaluate(
                    proposal=proposal,
                    investigation_history=history,
                    new_documents=documents_found,
                    known_missing_evidence=missing_evidence,
                ),
            )

            step_missing_evidence = evaluation.get("missing_evidence", [])
            for gap in step_missing_evidence:
                if gap not in missing_evidence:
                    missing_evidence.append(gap)

            graph_builder.on_evaluator_update(
                step=step_number,
                observation=evaluation["observation"],
                documents_found=documents_found,
                missing_evidence=step_missing_evidence,
                hypothesis=evaluation["hypothesis"],
                reasoning=evaluation["reasoning"],
                next_investigation=evaluation.get("next_investigation"),
            )

            steps.append(
                StepRecord(
                    step_number=step_number,
                    query=query,
                    category=category,
                    documents_found=documents_found,
                    observation=evaluation["observation"],
                    reasoning=evaluation["reasoning"],
                    hypothesis=evaluation["hypothesis"],
                    next_investigation=evaluation.get("next_investigation"),
                    evidence_summary=evaluation["evidence_summary"],
                    missing_evidence=step_missing_evidence,
                    continued=evaluation["continue"],
                )
            )
            history.append(
                {
                    "query": query,
                    "evidence_summary": evaluation["evidence_summary"],
                    "reasoning": evaluation["reasoning"],
                }
            )

            yield {
                "event": "evaluator_update",
                "step": step_number,
                "data": {
                    "observation": evaluation["observation"],
                    "reasoning": evaluation["reasoning"],
                    "hypothesis": evaluation["hypothesis"],
                    "next_investigation": evaluation.get("next_investigation"),
                    "evidence_summary": evaluation["evidence_summary"],
                    "missing_evidence": step_missing_evidence,
                    "continue": evaluation["continue"],
                },
            }
            yield _graph_event(graph_builder, step=step_number)

            consecutive_unproductive = 0 if new_documents else consecutive_unproductive + 1

            if not evaluation["continue"]:
                stop_reason = "evidence_sufficient"
                break

            if consecutive_unproductive >= _MAX_UNPRODUCTIVE_STEPS:
                # Early stop: repeated searches aren't turning up anything new,
                # so the knowledge gap is real rather than a matter of trying
                # one more rephrasing.
                stop_reason = "no_new_evidence"
                break

            # The evaluator's next query is not scoped to a known category —
            # it may be following a reference into a different document type.
            next_query = evaluation["next_query"]
            next_category = None
        else:
            stop_reason = "max_steps_reached"

        return _LoopResult(
            steps=steps,
            all_evidence=all_evidence,
            missing_evidence=missing_evidence,
            stop_reason_code=stop_reason,
        )


def _graph_event(graph_builder: InvestigationGraphBuilder, step: Optional[int]) -> InvestigationEvent:
    """Emit the current reasoning graph snapshot for live SSE consumers."""
    return {"event": "graph_update", "step": step, "data": {"graph": graph_builder.build()}}


def _normalize_query(query: str) -> str:
    """Collapse a query to lowercase, whitespace-normalized text for repeat detection.

    Deliberately simple (case/punctuation/whitespace-insensitive) rather than
    fuzzy — it only needs to catch the evaluator proposing the exact same or a
    trivially-reformatted search, not near-duplicates with different wording.
    """
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in query)
    return " ".join(cleaned.split())


def _run_stage(stage: str, fn):
    """Run a pipeline stage and tag any failure with its stage for SSE error reporting."""
    try:
        return fn()
    except InvestigationStageError:
        raise
    except Exception as exc:
        raise InvestigationStageError(stage, exc) from exc
