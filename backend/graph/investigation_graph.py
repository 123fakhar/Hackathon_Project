"""Build an InvestigationGraph incrementally from investigation SSE stages.

The graph is derived entirely from real investigation outputs — proposal text,
plan steps, retrieval rounds, evaluator observations, missing evidence, and
the final decision. Nothing is hardcoded per scenario.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Optional, TypedDict

from backend.agent.decision import DecisionResult
from backend.agent.planner import InvestigationPlan
from backend.constants import DOCUMENT_ID_PATTERN
from backend.retrieval.retriever import Document

GraphNodeType = str
GraphEdgeType = str


class GraphNode(TypedDict, total=False):
    id: str
    type: GraphNodeType
    label: str
    summary: str
    category: str
    document_id: str
    step: Optional[int]
    confidence: Optional[float]
    snippet: str
    stage: str
    round: int
    reasoning: str
    search_query: str
    support_count: int
    blockers: list[str]
    gap_kind: str
    title: str


class GraphEdge(TypedDict, total=False):
    source: str
    target: str
    type: GraphEdgeType
    weight: float
    contradiction_reason: str


class GraphStatistics(TypedDict, total=False):
    evidence_nodes: int
    findings: int
    gaps: int
    contradictions: int
    policies: int
    architecture_docs: int
    incident_docs: int
    customer_docs: int
    decision_confidence: float
    total_searches: int
    retrieval_rounds: int
    unique_findings: int
    missing_evidence: int
    meeting_notes: int
    slack_discussions: int
    jira_items: int
    average_evidence_strength: float
    average_edge_confidence: float


class InvestigationGraph(TypedDict):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    statistics: GraphStatistics


_CATEGORY_TO_NODE_TYPE: dict[str, str] = {
    "policies": "policy",
    "architecture_decisions": "architecture",
    "incidents": "incident",
    "customer_feedback": "customer",
}

_CATEGORY_BASE_WEIGHT: dict[str, float] = {
    "policies": 0.97,
    "architecture_decisions": 0.93,
    "incidents": 0.88,
    "customer_feedback": 0.76,
    "jira_history": 0.82,
    "slack": 0.61,
    "meetings": 0.70,
}

_STAGE_BY_TYPE: dict[str, str] = {
    "proposal": "proposal",
    "question": "questions",
    "search": "searches",
    "evidence": "evidence",
    "policy": "evidence",
    "architecture": "evidence",
    "incident": "evidence",
    "customer": "evidence",
    "finding": "findings",
    "gap": "missing_evidence",
    "decision": "decision",
    "recommendation": "recommendations",
}

_FINDING_STOPWORDS = frozenset(
    {
        "the", "a", "an", "and", "or", "to", "in", "on", "for", "of", "with", "that", "this",
        "was", "were", "is", "are", "be", "been", "not", "no", "retrieved", "evidence",
        "document", "documentation", "shows", "show", "found", "located", "based",
    }
)

_FINDING_SIMILARITY_THRESHOLD = 0.52


def _normalize_key(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text.lower().strip())
    return cleaned[:160]


def _slug_id(prefix: str, text: str) -> str:
    digest = hashlib.sha1(_normalize_key(text).encode("utf-8")).hexdigest()[:10]
    return f"{prefix}:{digest}"


def _normalize_query(query: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in query)
    return " ".join(cleaned.split())


def _truncate(text: str, limit: int = 220) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


class InvestigationGraphBuilder:
    """Incrementally constructs an InvestigationGraph as the controller runs."""

    PROPOSAL_ID = "proposal"
    DECISION_ID = "decision"
    RECOMMENDATION_ID = "recommendation"

    def __init__(self, proposal: str) -> None:
        self._proposal = proposal
        self._nodes: dict[str, GraphNode] = {}
        self._edges: list[GraphEdge] = []
        self._edge_keys: set[tuple[str, str, str]] = set()
        self._documents: dict[str, Document] = {}
        self._finding_keys: dict[str, str] = {}
        self._gap_keys: dict[str, str] = {}
        self._finding_ids: set[str] = set()
        self._gap_ids: set[str] = set()
        self._planned_questions: dict[str, str] = {}
        self._decision_confidence = 0.0
        self._search_count = 0
        self._round_count = 0
        self._contradiction_notes: list[tuple[str, str, str]] = []
        self._ensure_proposal()

    def on_plan_created(self, plan: InvestigationPlan) -> None:
        for plan_step in plan["investigation_plan"]:
            qid = f"question:plan:{plan_step['id']}"
            self._add_node(
                qid,
                "question",
                _truncate(plan_step["search_query"], 80),
                summary=plan_step["reason"],
                category=plan_step["check"],
            )
            self._add_edge(self.PROPOSAL_ID, qid, "investigates", 0.55)
            self._planned_questions[_normalize_query(plan_step["search_query"])] = qid

    def on_retrieval_started(self, step: int, query: str, category: Optional[str]) -> None:
        self._round_count = max(self._round_count, step)
        self._search_count += 1
        norm_query = _normalize_query(query)
        question_id = self._planned_questions.get(norm_query, f"question:{step}")
        if question_id not in self._nodes:
            self._add_node(
                question_id,
                "question",
                _truncate(query, 80),
                summary=query,
                step=step,
                round=step,
                category=category,
                search_query=query,
                stage="questions",
            )
            self._add_edge(self.PROPOSAL_ID, question_id, "investigates", 0.85)
        else:
            self._nodes[question_id]["step"] = step
            self._nodes[question_id]["round"] = step
            self._nodes[question_id]["search_query"] = query

        search_id = f"search:{step}"
        self._add_node(
            search_id,
            "search",
            f"Round {step} search",
            summary=query,
            step=step,
            round=step,
            category=category,
            search_query=query,
            stage="searches",
        )
        self._add_edge(question_id, search_id, "investigates", 0.9)

    def on_evidence_found(self, step: int, documents: list[Document]) -> None:
        search_id = f"search:{step}"
        for doc in documents:
            self._documents[doc.id] = doc
            node_type = _CATEGORY_TO_NODE_TYPE.get(doc.category, "evidence")
            snippet = _truncate(doc.summary or doc.content, 240)
            self._add_node(
                doc.id,
                node_type,
                doc.id,
                title=doc.title,
                summary=doc.summary or doc.title,
                category=doc.category,
                document_id=doc.id,
                snippet=snippet,
                step=step,
                round=step,
                stage="evidence",
            )
            retrieval_weight = round(_CATEGORY_BASE_WEIGHT.get(doc.category, 0.72), 2)
            self._add_edge(search_id, doc.id, "retrieved", retrieval_weight)

    def on_evaluator_update(
        self,
        step: int,
        observation: str,
        documents_found: list[Document],
        missing_evidence: list[str],
        hypothesis: str,
        reasoning: str = "",
        next_investigation: Optional[str] = None,
    ) -> None:
        finding_id = self._get_or_create_finding(observation)
        self._nodes[finding_id]["step"] = step
        self._nodes[finding_id]["round"] = step
        if hypothesis.strip():
            current = self._nodes[finding_id].get("summary") or ""
            if hypothesis not in current:
                self._nodes[finding_id]["summary"] = _truncate(
                    f"{current}\nHypothesis: {hypothesis}".strip(), 400
                )

        question_id = self._question_for_step(step)
        if question_id and question_id in self._nodes:
            why = reasoning.strip() or observation.strip()
            if next_investigation and next_investigation not in why:
                why = _truncate(f"{why}\nNext: {next_investigation}", 500)
            self._nodes[question_id]["reasoning"] = why

        search_id = f"search:{step}"
        self._add_edge(search_id, finding_id, "derived_from", 0.75)

        support_weights: list[float] = []
        for doc in documents_found:
            weight = self._support_weight(doc, observation)
            support_weights.append(weight)
            self._add_edge(doc.id, finding_id, "supports", weight)

        if support_weights:
            avg_weight = round(sum(support_weights) / len(support_weights), 2)
            self._nodes[finding_id]["confidence"] = avg_weight
        support_count = sum(
            1 for edge in self._edges if edge["target"] == finding_id and edge["type"] == "supports"
        )
        self._nodes[finding_id]["support_count"] = support_count

        for gap_text in missing_evidence:
            gap_id = self._get_or_create_gap(gap_text)
            self._add_edge(finding_id, gap_id, "requires", 0.72)
            self._add_edge(gap_id, finding_id, "depends_on", 0.68)
            if question_id:
                self._add_edge(question_id, gap_id, "derived_from", 0.65)

    def on_decision_ready(self, decision: DecisionResult) -> None:
        self._decision_confidence = decision["confidence"]
        decision_label = decision["decision"]
        blockers = _derive_blockers(decision, self._nodes, self._gap_ids, self._finding_ids)
        self._add_node(
            self.DECISION_ID,
            "decision",
            decision_label,
            summary=decision["outcome"],
            confidence=decision["confidence"],
            blockers=blockers,
            stage="decision",
        )
        self._add_node(
            self.RECOMMENDATION_ID,
            "recommendation",
            "Recommendation",
            summary=_truncate(decision["recommendation"], 400),
            confidence=decision["confidence"],
            stage="recommendations",
        )
        self._add_edge(self.PROPOSAL_ID, self.DECISION_ID, "contributes", 0.5)
        self._add_edge(self.DECISION_ID, self.RECOMMENDATION_ID, "derived_from", decision["confidence"])

        for finding_id in self._finding_ids:
            finding_conf = float(self._nodes[finding_id].get("confidence") or 0.78)
            self._add_edge(finding_id, self.DECISION_ID, "contributes", finding_conf)
            self._add_edge(finding_id, self.DECISION_ID, "depends_on", round(finding_conf * 0.95, 2))

        for gap_id in self._gap_ids:
            self._add_edge(gap_id, self.DECISION_ID, "blocks", 0.82)
            self._add_edge(gap_id, self.DECISION_ID, "depends_on", 0.8)

        for contradiction in decision.get("contradictions", []):
            doc_ids = _extract_document_ids(contradiction)
            for left, right in _pairwise(doc_ids):
                if left in self._nodes and right in self._nodes:
                    self._add_edge(left, right, "contradicts", 0.88, contradiction_reason=contradiction)
                    self._add_edge(right, left, "contradicts", 0.88, contradiction_reason=contradiction)
                    self._contradiction_notes.append((left, right, contradiction))

    def build(self) -> InvestigationGraph:
        return {
            "nodes": list(self._nodes.values()),
            "edges": list(self._edges),
            "statistics": self._statistics(),
        }

    def _ensure_proposal(self) -> None:
        self._add_node(
            self.PROPOSAL_ID,
            "proposal",
            _truncate(self._proposal, 90),
            summary=self._proposal,
            stage="proposal",
        )

    def _question_for_step(self, step: int) -> Optional[str]:
        search_id = f"search:{step}"
        for edge in self._edges:
            if edge["target"] == search_id and edge["type"] == "investigates":
                return edge["source"]
        return f"question:{step}" if f"question:{step}" in self._nodes else None

    def _get_or_create_finding(self, observation: str) -> str:
        similar_id = self._find_similar_finding(observation)
        if similar_id:
            existing_count = int(self._nodes[similar_id].get("support_count") or 0)
            self._nodes[similar_id]["support_count"] = existing_count
            return similar_id

        key = _normalize_key(observation)
        finding_id = _slug_id("finding", observation)
        self._finding_keys[key] = finding_id
        self._finding_ids.add(finding_id)
        self._add_node(
            finding_id,
            "finding",
            _truncate(observation, 90),
            title=_truncate(observation, 90),
            summary=observation,
            stage="findings",
        )
        return finding_id

    def _find_similar_finding(self, observation: str) -> Optional[str]:
        for finding_id in self._finding_ids:
            existing_text = self._nodes[finding_id].get("summary") or self._nodes[finding_id].get("label") or ""
            if _semantic_similarity(observation, existing_text) >= _FINDING_SIMILARITY_THRESHOLD:
                return finding_id
        return None

    def _get_or_create_gap(self, gap_text: str) -> str:
        key = _normalize_key(gap_text)
        if key in self._gap_keys:
            return self._gap_keys[key]
        gap_id = _slug_id("gap", gap_text)
        self._gap_keys[key] = gap_id
        self._gap_ids.add(gap_id)
        self._add_node(
            gap_id,
            "gap",
            _truncate(gap_text, 90),
            title=_truncate(gap_text, 90),
            summary=gap_text,
            gap_kind=_infer_gap_kind(gap_text),
            stage="missing_evidence",
        )
        return gap_id

    def _support_weight(self, doc: Document, finding_text: str) -> float:
        base = _CATEGORY_BASE_WEIGHT.get(doc.category, 0.72)
        text = finding_text.lower()
        if doc.id.lower() in text:
            base = min(1.0, base + 0.08)
        title = doc.title.lower()
        if title and title in text:
            base = min(1.0, base + 0.04)
        return round(base, 2)

    def _add_node(self, node_id: str, node_type: str, label: str, **extra: Any) -> None:
        if node_id in self._nodes:
            existing = self._nodes[node_id]
            for key, value in extra.items():
                if value is not None and value != "":
                    existing[key] = value  # type: ignore[literal-required]
            if label:
                existing["label"] = label
            return
        node: GraphNode = {
            "id": node_id,
            "type": node_type,
            "label": label,
        }
        if node_type in _STAGE_BY_TYPE and "stage" not in extra:
            node["stage"] = _STAGE_BY_TYPE[node_type]
        for key, value in extra.items():
            if value is not None and value != "":
                node[key] = value  # type: ignore[literal-required]
        self._nodes[node_id] = node

    def _add_edge(
        self,
        source: str,
        target: str,
        edge_type: str,
        weight: float,
        contradiction_reason: str = "",
    ) -> None:
        if source not in self._nodes or target not in self._nodes:
            return
        key = (source, target, edge_type)
        if key in self._edge_keys:
            for edge in self._edges:
                if edge["source"] == source and edge["target"] == target and edge["type"] == edge_type:
                    edge["weight"] = max(edge["weight"], round(weight, 2))
                    if contradiction_reason:
                        edge["contradiction_reason"] = contradiction_reason
                    return
            return
        self._edge_keys.add(key)
        edge: GraphEdge = {
            "source": source,
            "target": target,
            "type": edge_type,
            "weight": round(max(0.0, min(1.0, weight)), 2),
        }
        if contradiction_reason:
            edge["contradiction_reason"] = contradiction_reason
        self._edges.append(edge)

    def _statistics(self) -> GraphStatistics:
        evidence_types = {"evidence", "policy", "architecture", "incident", "customer"}
        evidence_nodes = sum(1 for node in self._nodes.values() if node["type"] in evidence_types)
        contradictions = sum(1 for edge in self._edges if edge["type"] == "contradicts") // 2
        support_weights = [edge["weight"] for edge in self._edges if edge["type"] == "supports"]
        all_weights = [edge["weight"] for edge in self._edges]
        return {
            "evidence_nodes": evidence_nodes,
            "findings": len(self._finding_ids),
            "unique_findings": len(self._finding_ids),
            "gaps": len(self._gap_ids),
            "missing_evidence": len(self._gap_ids),
            "contradictions": contradictions,
            "policies": sum(1 for node in self._nodes.values() if node["type"] == "policy"),
            "architecture_docs": sum(
                1 for node in self._nodes.values() if node["type"] == "architecture"
            ),
            "incident_docs": sum(1 for node in self._nodes.values() if node["type"] == "incident"),
            "customer_docs": sum(1 for node in self._nodes.values() if node["type"] == "customer"),
            "meeting_notes": sum(
                1 for node in self._nodes.values() if node.get("category") == "meetings"
            ),
            "slack_discussions": sum(
                1 for node in self._nodes.values() if node.get("category") == "slack"
            ),
            "jira_items": sum(
                1 for node in self._nodes.values() if node.get("category") == "jira_history"
            ),
            "total_searches": self._search_count,
            "retrieval_rounds": self._round_count,
            "decision_confidence": round(self._decision_confidence, 2),
            "average_evidence_strength": round(
                sum(support_weights) / len(support_weights) if support_weights else 0.0, 2
            ),
            "average_edge_confidence": round(
                sum(all_weights) / len(all_weights) if all_weights else 0.0, 2
            ),
        }


def _extract_document_ids(text: str) -> list[str]:
    seen: list[str] = []
    for match in DOCUMENT_ID_PATTERN.finditer(text):
        doc_id = match.group(0).upper()
        if doc_id not in seen:
            seen.append(doc_id)
    return seen


def _pairwise(items: list[str]) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for index, left in enumerate(items):
        for right in items[index + 1 :]:
            pairs.append((left, right))
    return pairs


def _token_set(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return {token for token in tokens if len(token) > 2 and token not in _FINDING_STOPWORDS}


def _semantic_similarity(left: str, right: str) -> float:
    left_tokens = _token_set(left)
    right_tokens = _token_set(right)
    if not left_tokens or not right_tokens:
        return 0.0
    union = left_tokens | right_tokens
    return len(left_tokens & right_tokens) / len(union)


def _infer_gap_kind(gap_text: str) -> str:
    lowered = gap_text.lower()
    if any(word in lowered for word in ("policy", "pol-", "compliance", "governance")):
        return "Policy requirement"
    if any(word in lowered for word in ("approv", "sign-off", "signoff", "cto", "executive")):
        return "Missing approval"
    return "Blocking issue"


def _derive_blockers(
    decision: DecisionResult,
    nodes: dict[str, GraphNode],
    gap_ids: set[str],
    finding_ids: set[str],
) -> list[str]:
    blockers: list[str] = []
    for gap_id in gap_ids:
        label = nodes.get(gap_id, {}).get("label")
        if label and label not in blockers:
            blockers.append(label)
    for bullet in decision.get("reasoning", [])[:4]:
        trimmed = _truncate(bullet, 120)
        if trimmed and trimmed not in blockers:
            blockers.append(trimmed)
    if not blockers:
        for finding_id in list(finding_ids)[:3]:
            label = nodes.get(finding_id, {}).get("label")
            if label:
                blockers.append(label)
    return blockers[:6]
