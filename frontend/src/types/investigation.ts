/**
 * Mirrors the JSON contracts produced by the DecisionForge backend
 * (backend/agent/planner.py, evaluator.py, decision.py, controller.py).
 */

import type { InvestigationGraph } from './graph';

export interface PlanStep {
  id: number;
  check: string;
  reason: string;
  search_query: string;
}

export interface InvestigationPlan {
  goal: string;
  investigation_plan: PlanStep[];
}

export interface EnterpriseDocument {
  id: string;
  category: string;
  title: string;
  summary: string;
  content: string;
  references: string[];
  raw: Record<string, unknown>;
}

export interface StepRecord {
  step_number: number;
  query: string;
  category: string | null;
  documents_found: EnterpriseDocument[];
  observation: string;
  reasoning: string;
  hypothesis: string;
  next_investigation: string | null;
  evidence_summary: string;
  missing_evidence: string[];
  continued: boolean;
}

export type Decision = 'Approve' | 'Reject' | 'Needs More Information';

export interface DecisionResult {
  decision: Decision;
  confidence: number;
  confidence_explanation: string;
  outcome: string;
  reasoning: string[];
  evidence_found: string[];
  evidence_missing: string[];
  contradictions: string[];
  risks: string[];
  recommendation: string;
  citations: string[];
  recommended_actions: string[];
  stop_reason: string;
}

export interface TicketResult {
  tool: string;
  status: string;
  artifact: string;
  ticket_id: string;
}

export interface MemoResult {
  tool: string;
  status: string;
  artifact: string;
}

export interface InvestigationSummary {
  searches_performed: number;
  documents_retrieved: number;
  evidence_used: number;
  missing_evidence: string[];
  decision: Decision;
  confidence: number;
}

export interface InvestigationResult {
  proposal: string;
  plan: InvestigationPlan;
  steps: StepRecord[];
  decision: DecisionResult;
  ticket: TicketResult;
  memo: MemoResult;
  summary: InvestigationSummary;
  graph: InvestigationGraph;
}

/**
 * Mirrors the Server-Sent Event payloads yielded by
 * `backend.agent.controller.Controller.run_stream` and relayed verbatim by
 * `POST /investigate`. Each event is a single named moment in the
 * investigation (no separate "started"/"completed" pairing) — "data" holds
 * whatever result was already produced at that moment; see
 * `backend/agent/controller.py` for the exact shape per event.
 *
 * `retrieval_started` / `evidence_found` / `evaluator_update` /
 * `retrieval_requested` repeat once per retrieval round until the evaluator
 * is satisfied (or a stop condition is hit); every other event happens
 * exactly once. `error` is not emitted by the Controller — it's synthesized
 * by `backend/main.py` if an upstream stage raises mid-stream.
 */
export type InvestigationProgressEventName =
  | 'plan_created'
  | 'retrieval_started'
  | 'evidence_found'
  | 'evaluator_update'
  | 'retrieval_requested'
  | 'graph_update'
  | 'decision_ready'
  | 'ticket_created'
  | 'memo_created'
  | 'completed';

export type InvestigationEventName = InvestigationProgressEventName | 'error';

/** Progress events emitted by the Controller during a normal investigation. */
export interface InvestigationProgressEvent {
  event: InvestigationProgressEventName;
  step?: number;
  data: Record<string, unknown>;
}

/** Structured error event synthesized by `backend/main.py` when a stage fails mid-stream. */
export interface InvestigationErrorEvent {
  event: 'error';
  stage: string;
  type: string;
  message: string;
}

export type InvestigationEvent = InvestigationProgressEvent | InvestigationErrorEvent;

export interface PlanCreatedData {
  proposal: string;
  plan: InvestigationPlan;
}

export interface RetrievalStartedData {
  query: string;
  category: string | null;
}

export interface EvidenceFoundData {
  query: string;
  category: string | null;
  documents_found: EnterpriseDocument[];
  new_documents_count: number;
}

export interface EvaluatorUpdateData {
  observation: string;
  reasoning: string;
  hypothesis: string;
  next_investigation: string | null;
  evidence_summary: string;
  missing_evidence: string[];
  continue: boolean;
}

export interface GraphUpdateData {
  graph: InvestigationGraph;
}

export interface RetrievalRequestedData {
  next_query: string;
  category: string | null;
}

export interface DecisionReadyData {
  decision: DecisionResult;
}

export interface TicketCreatedData {
  ticket: TicketResult;
}

export interface MemoCreatedData {
  memo: MemoResult;
}

export interface CompletedData {
  result: InvestigationResult;
}
