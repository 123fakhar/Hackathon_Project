"""FastAPI application for DecisionForge.

Wires the full plan -> retrieve/evaluate -> decide -> act loop behind a
single POST /investigate endpoint, streamed to the client as Server-Sent
Events so the frontend can render the investigation live — plan_created,
retrieval_started, evidence_found, evaluator_update, retrieval_requested,
decision_ready, ticket_created, memo_created, completed — without polling.
The active LLM provider is validated and logged on startup so a
misconfigured environment (e.g. a missing VULTR_API_KEY) fails immediately
and loudly, rather than during the first live investigation.

Planner, Evaluator, DecisionMaker, and Controller are used exactly as they
already exist and are not modified by this file — streaming is done purely
by relaying `Controller.run_stream`'s events over the wire, with no new
business logic.
"""

from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Iterator, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from backend.agent.controller import Controller, InvestigationEvent
from backend.agent.decision import DecisionMaker
from backend.agent.evaluator import Evaluator
from backend.agent.planner import Planner
from backend.config import settings
from backend.errors import InvestigationStageError
from backend.llm.vultr_provider import VultrProvider
from backend.retrieval.vultr_retriever import VultrRetriever

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


class ProposalRequest(BaseModel):
    """Request body for POST /investigate."""

    proposal: str = Field(..., min_length=1, description="The business proposal to investigate.")


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Validate the active LLM provider, log it, then build the shared Controller.

    Failing fast here (instead of on the first request) means a bad .env is
    caught the moment the server starts, which matters for a live demo.
    """
    settings.validate_active_provider()
    logger.info(
        "DecisionForge starting up. llm_provider=%s reasoning_model=%s vultr_retriever_model=%s",
        settings.llm_provider.value,
        settings.active_model(),
        settings.vultr_retriever_model,
    )

    reasoning_provider = VultrProvider()
    retriever = VultrRetriever()
    indexed_documents = retriever.validate_corpus()
    logger.info("Enterprise corpus loaded: %d document(s) from %s", indexed_documents, settings.data_dir)

    app.state.reasoning_provider = reasoning_provider
    app.state.retriever = retriever
    app.state.indexed_documents = indexed_documents
    app.state.controller = Controller(
        planner=Planner(llm=reasoning_provider),
        retriever=retriever,
        evaluator=Evaluator(llm=reasoning_provider),
        decision_maker=DecisionMaker(llm=reasoning_provider),
    )
    logger.info("Controller initialized. DecisionForge is ready.")

    yield


app = FastAPI(
    title="DecisionForge",
    description="Enterprise Decision Validation Agent",
    lifespan=_lifespan,
)

# Hackathon demo: the frontend may be served from any origin/port.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_controller(request: Request) -> Controller:
    controller: Optional[Controller] = getattr(request.app.state, "controller", None)
    if controller is None:
        raise HTTPException(status_code=503, detail="Agent is not ready yet.")
    return controller


def _sse_event(event: InvestigationEvent) -> str:
    """Serialize one Controller progress event as a single SSE `data:` frame.

    `jsonable_encoder` handles the dataclasses (Document, StepRecord) that
    show up inside event payloads the same way FastAPI already encoded them
    in the old JSON response, so the wire format for that data is unchanged
    — only how it's delivered (incrementally vs. all at once) is different.
    """
    return f"data: {json.dumps(jsonable_encoder(event))}\n\n"


def _structured_error_event(exc: Exception) -> dict[str, Any]:
    """Build a structured SSE error payload without stack traces."""
    if isinstance(exc, InvestigationStageError):
        stage = exc.stage
        cause = exc.cause
    else:
        stage = "decision"
        cause = exc
    return {
        "event": "error",
        "stage": stage,
        "type": type(cause).__name__,
        "message": str(cause),
    }


def _error_sse_event(exc: Exception) -> str:
    return f"data: {json.dumps(_structured_error_event(exc))}\n\n"


def _stream_investigation(controller: Controller, proposal: str) -> Iterator[str]:
    """Run the investigation and yield each Controller event as an SSE frame.

    Errors are caught here rather than raised, because by the time an
    upstream stage fails the response has already started streaming and an
    HTTP status code can no longer be changed — instead, the error is sent
    as a final structured `event: "error"` frame so the client can detect
    and display it.
    """
    try:
        for event in controller.run_stream(proposal):
            yield _sse_event(event)
    except InvestigationStageError as exc:
        logger.error(
            "Investigation failed at stage=%s (%s): %s",
            exc.stage,
            type(exc.cause).__name__,
            exc.cause,
        )
        yield _error_sse_event(exc)
    except Exception:  # noqa: BLE001 - top-level safety net so the stream always terminates cleanly
        logger.exception("Investigation failed unexpectedly.")
        yield _error_sse_event(
            InvestigationStageError("decision", RuntimeError("Internal error during investigation."))
        )


@app.get("/health")
def health(request: Request) -> dict[str, Any]:
    """Report backend readiness and configuration without exposing secrets."""
    retriever: Optional[VultrRetriever] = getattr(request.app.state, "retriever", None)
    indexed_documents = getattr(request.app.state, "indexed_documents", None)
    if retriever is not None and indexed_documents is None:
        indexed_documents = retriever.document_count

    outputs_dir = settings.outputs_dir
    outputs_ready = outputs_dir.exists() and outputs_dir.is_dir()

    return {
        "status": "ok" if retriever is not None else "starting",
        "reasoning_provider": settings.llm_provider.value,
        "retrieval_provider": "vultr",
        "reasoning_model": settings.active_model(),
        "retrieval_model": settings.vultr_retriever_model,
        "indexed_documents": indexed_documents if indexed_documents is not None else 0,
        "outputs_directory": str(outputs_dir),
        "outputs_directory_ready": outputs_ready,
        "api_configured": bool(settings.vultr_api_key),
    }


@app.post("/investigate")
def investigate(payload: ProposalRequest, request: Request) -> StreamingResponse:
    """Stream a full investigation for the given proposal as Server-Sent Events.

    Workflow: receive the proposal -> delegate to the Controller (plan ->
    retrieve/evaluate loop -> decide -> create ticket), relaying each named
    event to the client as it happens instead of waiting for the whole
    investigation to finish. The final event (`event: "completed"`) carries
    the complete result, equivalent to what a synchronous JSON response would
    return in one shot.
    """
    controller = _get_controller(request)

    proposal = payload.proposal.strip()
    if not proposal:
        raise HTTPException(status_code=400, detail="'proposal' must not be empty.")

    logger.info("Received investigation request: %.120s", proposal)
    return StreamingResponse(
        _stream_investigation(controller, proposal),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            # Disables response buffering on nginx-style proxies so events
            # reach the client as they're yielded, not batched at the end.
            "X-Accel-Buffering": "no",
        },
    )
