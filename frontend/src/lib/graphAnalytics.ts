import type { GraphEdge, GraphNode, GraphNodeType, InvestigationGraph } from '../types/graph';

const EVIDENCE_TYPES = new Set<GraphNodeType>([
  'evidence',
  'policy',
  'architecture',
  'incident',
  'customer',
]);

const STAGE_RANK: Record<string, number> = {
  proposal: 0,
  questions: 1,
  searches: 2,
  evidence: 3,
  findings: 4,
  missing_evidence: 5,
  decision: 6,
  recommendations: 7,
};

export function nodeStage(node: GraphNode): string {
  if (node.stage) return node.stage;
  const typeStage: Partial<Record<GraphNodeType, string>> = {
    proposal: 'proposal',
    question: 'questions',
    search: 'searches',
    evidence: 'evidence',
    policy: 'evidence',
    architecture: 'evidence',
    incident: 'evidence',
    customer: 'evidence',
    finding: 'findings',
    gap: 'missing_evidence',
    decision: 'decision',
    recommendation: 'recommendations',
  };
  return typeStage[node.type] ?? 'evidence';
}

export function nodeStageRank(node: GraphNode): number {
  return STAGE_RANK[nodeStage(node)] ?? 3;
}

export function isEvidenceType(type: GraphNodeType): boolean {
  return EVIDENCE_TYPES.has(type);
}

/** Hide direct evidence→decision shortcuts so the causal story reads finding/gap→decision. */
export function filterStoryEdges(edges: GraphEdge[], nodesById: Map<string, GraphNode>): GraphEdge[] {
  return edges.filter((edge) => {
    const source = nodesById.get(edge.source);
    if (!source) return true;
    if (
      edge.target === 'decision' &&
      (edge.type === 'contributes' || edge.type === 'supports') &&
      isEvidenceType(source.type)
    ) {
      return false;
    }
    return true;
  });
}

export function buildAdjacency(edges: GraphEdge[]) {
  const upstream = new Map<string, Set<string>>();
  const downstream = new Map<string, Set<string>>();

  const link = (from: string, to: string) => {
    if (!downstream.has(from)) downstream.set(from, new Set());
    if (!upstream.has(to)) upstream.set(to, new Set());
    downstream.get(from)!.add(to);
    upstream.get(to)!.add(from);
  };

  edges.forEach((edge) => link(edge.source, edge.target));
  return { upstream, downstream };
}

export function collectHighlightChain(
  nodeId: string,
  edges: GraphEdge[],
): Set<string> {
  const { upstream, downstream } = buildAdjacency(edges);
  const highlighted = new Set<string>([nodeId]);

  const walkUp = (id: string) => {
    upstream.get(id)?.forEach((parent) => {
      if (!highlighted.has(parent)) {
        highlighted.add(parent);
        walkUp(parent);
      }
    });
  };

  const walkDown = (id: string) => {
    downstream.get(id)?.forEach((child) => {
      if (!highlighted.has(child)) {
        highlighted.add(child);
        walkDown(child);
      }
    });
  };

  walkUp(nodeId);
  walkDown(nodeId);
  return highlighted;
}

export function enrichGraphNode(node: GraphNode, edges: GraphEdge[]): GraphNode {
  if (node.type !== 'finding') return node;

  const supportEdges = edges.filter((edge) => edge.target === node.id && edge.type === 'supports');
  const supportCount = node.support_count ?? supportEdges.length;
  const confidence =
    node.confidence ??
    (supportEdges.length
      ? supportEdges.reduce((sum, edge) => sum + edge.weight, 0) / supportEdges.length
      : undefined);

  return {
    ...node,
    support_count: supportCount,
    confidence: confidence ?? node.confidence,
  };
}

export function enrichInvestigationGraph(graph: InvestigationGraph): InvestigationGraph {
  const nodesById = new Map(graph.nodes.map((node) => [node.id, node]));
  const edges = filterStoryEdges(graph.edges, nodesById);
  const nodes = graph.nodes.map((node) => enrichGraphNode(node, graph.edges));
  return { nodes, edges, statistics: graph.statistics };
}

export function sortNodesForReveal(nodes: GraphNode[]): GraphNode[] {
  return [...nodes].sort((left, right) => {
    const stageDiff = nodeStageRank(left) - nodeStageRank(right);
    if (stageDiff !== 0) return stageDiff;
    return (left.round ?? left.step ?? 0) - (right.round ?? right.step ?? 0);
  });
}

export function edgeTooltip(edge: GraphEdge, nodesById: Map<string, GraphNode>): string {
  const source = nodesById.get(edge.source);
  const target = nodesById.get(edge.target);
  const sourceLabel = source?.label ?? edge.source;
  const targetLabel = target?.label ?? edge.target;

  if (edge.type === 'contradicts') {
    return edge.contradiction_reason
      ? `Conflict: ${edge.contradiction_reason}`
      : `Contradiction between ${sourceLabel} and ${targetLabel}`;
  }
  if (edge.type === 'supports') {
    return `Supports finding\nConfidence: ${Math.round(edge.weight * 100)}%`;
  }
  if (edge.type === 'blocks') {
    return `Blocks decision\nSeverity: ${Math.round(edge.weight * 100)}%`;
  }
  if (edge.type === 'contributes') {
    return `Contributes to decision\nConfidence: ${Math.round(edge.weight * 100)}%`;
  }
  return `${edge.type.replace(/_/g, ' ')}\nConfidence: ${Math.round(edge.weight * 100)}%`;
}

export function edgeStrokeWidth(weight: number): number {
  if (weight > 0.9) return 4;
  if (weight >= 0.75) return 2.75;
  return 1.5;
}

export function edgeOpacity(weight: number): number {
  return 0.28 + weight * 0.72;
}

export const STAGE_LABELS = [
  'Proposal',
  'Questions',
  'Searches',
  'Evidence',
  'Findings',
  'Missing Evidence',
  'Decision',
  'Recommendations',
];
