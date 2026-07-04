/** Mirrors backend/graph/investigation_graph.py */

export type GraphNodeType =
  | 'proposal'
  | 'question'
  | 'search'
  | 'evidence'
  | 'finding'
  | 'gap'
  | 'policy'
  | 'architecture'
  | 'incident'
  | 'customer'
  | 'decision'
  | 'recommendation';

export type GraphEdgeType =
  | 'investigates'
  | 'retrieved'
  | 'supports'
  | 'contradicts'
  | 'requires'
  | 'depends_on'
  | 'blocked_by'
  | 'blocks'
  | 'contributes'
  | 'derived_from';

export interface GraphNode {
  id: string;
  type: GraphNodeType;
  label: string;
  summary?: string;
  category?: string;
  document_id?: string;
  step?: number | null;
  round?: number | null;
  confidence?: number | null;
  snippet?: string;
  stage?: string;
  reasoning?: string;
  search_query?: string;
  support_count?: number;
  blockers?: string[];
  gap_kind?: string;
  title?: string;
}

export interface GraphEdge {
  source: string;
  target: string;
  type: GraphEdgeType;
  weight: number;
  contradiction_reason?: string;
}

export interface GraphStatistics {
  evidence_nodes: number;
  findings: number;
  gaps: number;
  contradictions: number;
  policies: number;
  architecture_docs: number;
  incident_docs: number;
  customer_docs: number;
  decision_confidence: number;
  total_searches?: number;
  retrieval_rounds?: number;
  unique_findings?: number;
  missing_evidence?: number;
  meeting_notes?: number;
  slack_discussions?: number;
  jira_items?: number;
  average_evidence_strength?: number;
  average_edge_confidence?: number;
}

export interface InvestigationGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
  statistics: GraphStatistics;
}

export interface GraphUpdateData {
  graph: InvestigationGraph;
}
