"""Shared parsing helpers for turning raw LLM text output into structured data."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any


def strip_code_fences(text: str) -> str:
    """Strip a leading/trailing ```json ... ``` (or plain ```) fence, if present."""
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.split("```", 2)[1]
        if stripped.startswith("json"):
            stripped = stripped[len("json") :]
    return stripped.strip()


def parse_json_object(
    raw: str,
    *,
    error_factory: Callable[[str], Exception],
    label: str,
) -> dict[str, Any]:
    """Parse a JSON object from raw LLM text, raising `error_factory(message)` on failure."""
    try:
        data = json.loads(strip_code_fences(raw))
    except json.JSONDecodeError as exc:
        raise error_factory(f"{label} did not return valid JSON: {exc}\nRaw: {raw}") from exc
    return data
