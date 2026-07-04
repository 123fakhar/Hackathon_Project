"""Retry helper for transient Vultr API failures."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import TypeVar

import requests
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAIError

logger = logging.getLogger(__name__)

_MAX_ATTEMPTS = 3
_INITIAL_BACKOFF_SECONDS = 1.0
_TRANSIENT_HTTP_STATUSES = frozenset({429, 500, 502, 503})

T = TypeVar("T")


def is_transient_openai_error(exc: OpenAIError) -> bool:
    """Return True when an OpenAI SDK error is worth retrying."""
    if isinstance(exc, (APITimeoutError, APIConnectionError)):
        return True
    if isinstance(exc, APIStatusError):
        return exc.status_code in _TRANSIENT_HTTP_STATUSES
    return False


def is_transient_request_error(exc: requests.RequestException) -> bool:
    """Return True when a requests error is worth retrying."""
    if isinstance(exc, (requests.Timeout, requests.ConnectionError)):
        return True
    response = getattr(exc, "response", None)
    if response is not None:
        return response.status_code in _TRANSIENT_HTTP_STATUSES
    return False


def call_with_retry(
    fn: Callable[[], T],
    *,
    is_retryable: Callable[[Exception], bool],
    label: str,
) -> T:
    """Call `fn` up to three times with exponential backoff on transient failures."""
    delay = _INITIAL_BACKOFF_SECONDS
    last_exc: Exception | None = None

    for attempt in range(1, _MAX_ATTEMPTS + 1):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            if not is_retryable(exc) or attempt == _MAX_ATTEMPTS:
                raise
            logger.warning(
                "%s failed on attempt %d/%d: %s — retrying in %.1fs",
                label,
                attempt,
                _MAX_ATTEMPTS,
                exc,
                delay,
            )
            time.sleep(delay)
            delay *= 2

    assert last_exc is not None
    raise last_exc
