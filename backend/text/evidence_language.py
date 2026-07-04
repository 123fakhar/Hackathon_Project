"""Retrieval-aware language helpers for investigation outputs.

Enterprise investigations only search an indexed corpus — outputs must never
claim that something definitively does not exist outside that corpus.
"""

from __future__ import annotations

import re

# Phrases that incorrectly imply absolute non-existence rather than a retrieval gap.
_ABSOLUTE_CLAIM_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\bno evidence exists\b", re.IGNORECASE),
        "no retrieved document demonstrates",
    ),
    (
        re.compile(r"\bthere is no evidence\b", re.IGNORECASE),
        "the available retrieved evidence does not show",
    ),
    (
        re.compile(r"\bthere was no evidence\b", re.IGNORECASE),
        "the investigation did not locate evidence",
    ),
    (
        re.compile(r"\bno such (approval|document|evidence|sign[- ]off|proof)\b", re.IGNORECASE),
        r"no retrieved document shows such \1",
    ),
    (
        re.compile(r"\bdoes not exist\b", re.IGNORECASE),
        "was not found in the retrieved evidence",
    ),
    (
        re.compile(r"\bwas not found\b(?!\s+in the retrieved)", re.IGNORECASE),
        "was not found in the retrieved evidence",
    ),
    (
        re.compile(r"\bno documentation (?:exists|was found)\b", re.IGNORECASE),
        "no retrieved documentation demonstrates",
    ),
    (
        re.compile(r"\bno evidence of\b", re.IGNORECASE),
        "the retrieved evidence does not show",
    ),
    (
        re.compile(r"\bno evidence that\b", re.IGNORECASE),
        "no retrieved document demonstrates that",
    ),
    (
        re.compile(r"\bno evidence was found\b", re.IGNORECASE),
        "the investigation did not locate",
    ),
    (
        re.compile(r"\bno evidence shows\b", re.IGNORECASE),
        "the retrieved evidence does not show",
    ),
    (
        re.compile(r"\bno evidence confirms\b", re.IGNORECASE),
        "the retrieved evidence does not confirm",
    ),
    (
        re.compile(r"\bno evidence indicates\b", re.IGNORECASE),
        "the retrieved evidence does not indicate",
    ),
    (
        re.compile(r"\bno confirmation that\b", re.IGNORECASE),
        "the retrieved evidence does not confirm that",
    ),
]

_RETRIEVAL_AWARE_PREFIXES = (
    "based on the retrieved evidence",
    "we found no documentation",
    "no retrieved document",
    "the investigation did not locate",
    "the available evidence does not show",
    "the available retrieved evidence",
)


def soften_retrieval_claims(text: str) -> str:
    """Rewrite absolute non-existence claims into retrieval-aware language."""
    result = text.strip()
    if not result:
        return result
    for pattern, replacement in _ABSOLUTE_CLAIM_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


def format_missing_evidence_gap(gap: str) -> str:
    """Ensure a missing-evidence bullet reflects corpus search limits."""
    softened = soften_retrieval_claims(gap)
    lowered = softened.lower()
    if any(lowered.startswith(prefix) for prefix in _RETRIEVAL_AWARE_PREFIXES):
        return softened
    if softened.lower().startswith("no "):
        return f"We found no documentation showing {softened[3:].lstrip()}"
    return f"The investigation did not locate documentation showing {softened[0].lower() + softened[1:] if softened else softened}"


def soften_retrieval_claims_list(items: list[str]) -> list[str]:
    return [soften_retrieval_claims(item) for item in items]


def format_missing_evidence_gaps(items: list[str]) -> list[str]:
    return [format_missing_evidence_gap(item) for item in items if item.strip()]
