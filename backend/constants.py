"""Shared enterprise dataset and investigation category constants.

Centralizes category lists, human-readable labels, document-id prefix mappings,
and ticket-routing metadata so planner, evaluator, decision, and ticket tools
never drift apart with duplicate copies of the same values.
"""

from __future__ import annotations

import re

VALID_CATEGORIES: tuple[str, ...] = (
    "architecture_decisions",
    "incidents",
    "customer_feedback",
    "policies",
    "jira_history",
    "slack",
    "meetings",
)

CATEGORY_LABELS: dict[str, str] = {
    "architecture_decisions": "Architecture Decisions",
    "incidents": "Incidents",
    "customer_feedback": "Customer Feedback",
    "policies": "Policies",
    "jira_history": "Jira History",
    "slack": "Slack",
    "meetings": "Meeting Notes",
}

# Every document id in the enterprise dataset follows "<PREFIX>-<number>".
ID_PREFIX_TO_CATEGORY: dict[str, str] = {
    "ADR": "architecture_decisions",
    "INC": "incidents",
    "CF": "customer_feedback",
    "POL": "policies",
    "JIRA": "jira_history",
    "SLACK": "slack",
    "MEET": "meetings",
}

# Which team typically owns follow-up for evidence found in each category.
CATEGORY_OWNERS: dict[str, str] = {
    "architecture_decisions": "Engineering / Architecture Review Board",
    "incidents": "Site Reliability Engineering",
    "customer_feedback": "Customer Success",
    "policies": "Compliance & Governance",
    "jira_history": "Engineering Team",
    "slack": "Engineering Team",
    "meetings": "Program Management",
}

DOCUMENT_ID_PATTERN = re.compile(r"\b([A-Za-z]+)-\d+\b")

UNASSIGNED_OWNER = "Unassigned (no citations to infer an owning team from)"
