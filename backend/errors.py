"""Structured investigation errors for SSE error reporting."""

from __future__ import annotations


class InvestigationStageError(RuntimeError):
    """Wraps a stage failure with the pipeline stage that was active when it occurred."""

    def __init__(self, stage: str, cause: Exception) -> None:
        self.stage = stage
        self.cause = cause
        super().__init__(str(cause))
