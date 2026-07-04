import type { Edge, Node } from '@xyflow/react';
import type { GraphEdge, GraphNode } from '../types/graph';
import {
  edgeOpacity,
  edgeStrokeWidth,
  nodeStage,
  nodeStageRank,
  STAGE_LABELS,
} from './graphAnalytics';

const STAGE_VERTICAL_GAP = 130;
const STAGE_HORIZONTAL_GAP = 36;

export interface ReasoningNodeData extends Record<string, unknown> {
  graphNode: GraphNode;
  isNew?: boolean;
  dimmed?: boolean;
  highlighted?: boolean;
  highContrast?: boolean;
}

export interface ReasoningEdgeData extends Record<string, unknown> {
  edgeType: GraphEdge['type'];
  weight: number;
  tooltip?: string;
  dimmed?: boolean;
  highlighted?: boolean;
  contradictionReason?: string;
}

function nodeDimensions(node: GraphNode): { width: number; height: number } {
  if (node.type === 'decision') return { width: 280, height: 120 };
  if (node.type === 'recommendation') return { width: 260, height: 96 };
  if (node.type === 'finding' || node.type === 'gap') return { width: 280, height: 108 };
  if (node.type === 'question') return { width: 280, height: 100 };
  if (node.type === 'proposal') return { width: 260, height: 88 };
  return { width: 230, height: 84 };
}

export function layoutInvestigationGraph(
  graphNodes: GraphNode[],
  graphEdges: GraphEdge[],
  options: {
    previousNodeIds?: Set<string>;
    visibleNodeIds?: Set<string>;
    stageLabels?: boolean;
  } = {},
): { nodes: Node<ReasoningNodeData>[]; edges: Edge<ReasoningEdgeData>[]; stageBands: Array<{ y: number; label: string }> } {
  const previousNodeIds = options.previousNodeIds ?? new Set<string>();
  const visibleIds = options.visibleNodeIds ?? new Set(graphNodes.map((node) => node.id));
  const visibleNodes = graphNodes.filter((node) => visibleIds.has(node.id));

  const stageBuckets = new Map<number, GraphNode[]>();
  visibleNodes.forEach((node) => {
    const rank = nodeStageRank(node);
    if (!stageBuckets.has(rank)) stageBuckets.set(rank, []);
    stageBuckets.get(rank)!.push(node);
  });

  const layoutedNodes: Node<ReasoningNodeData>[] = [];
  const stageBands: Array<{ y: number; label: string }> = [];

  Array.from(stageBuckets.entries())
    .sort(([left], [right]) => left - right)
    .forEach(([rank, nodes]) => {
      const sorted = [...nodes].sort((left, right) => {
        const roundDiff = (left.round ?? left.step ?? 0) - (right.round ?? right.step ?? 0);
        if (roundDiff !== 0) return roundDiff;
        return left.label.localeCompare(right.label);
      });

      const rowWidth = sorted.reduce((sum, node) => sum + nodeDimensions(node).width + STAGE_HORIZONTAL_GAP, 0);
      let x = -rowWidth / 2;
      const y = rank * STAGE_VERTICAL_GAP;

      stageBands.push({ y, label: STAGE_LABELS[rank] ?? nodeStage(sorted[0]) });

      sorted.forEach((graphNode) => {
        const size = nodeDimensions(graphNode);
        layoutedNodes.push({
          id: graphNode.id,
          type: 'reasoning',
          data: {
            graphNode,
            isNew: !previousNodeIds.has(graphNode.id),
          },
          position: { x, y },
          ariaLabel: `${graphNode.type} node: ${graphNode.label}`,
        });
        x += size.width + STAGE_HORIZONTAL_GAP;
      });
    });

  const visibleEdgeNodeIds = visibleIds;
  const flowEdges: Edge<ReasoningEdgeData>[] = graphEdges
    .filter((edge) => visibleEdgeNodeIds.has(edge.source) && visibleEdgeNodeIds.has(edge.target))
    .map((edge, index) => {
      const isContradiction = edge.type === 'contradicts';
      const strokeWidth = edgeStrokeWidth(edge.weight);
      const opacity = edgeOpacity(edge.weight);
      return {
        id: `${edge.source}-${edge.type}-${edge.target}-${index}`,
        source: edge.source,
        target: edge.target,
        type: isContradiction ? 'reasoning' : 'reasoning',
        data: {
          edgeType: edge.type,
          weight: edge.weight,
          contradictionReason: edge.contradiction_reason,
        },
        animated: isContradiction || edge.type === 'retrieved' || edge.type === 'investigates',
        style: {
          stroke: isContradiction ? '#ef4444' : edge.type === 'blocks' ? '#f97316' : edge.type === 'supports' ? '#34d399' : '#64748b',
          strokeWidth,
          opacity,
        },
      };
    });

  return { nodes: layoutedNodes, edges: flowEdges, stageBands };
}

export function relatedNodeIds(nodeId: string, edges: GraphEdge[]): string[] {
  const related = new Set<string>();
  edges.forEach((edge) => {
    if (edge.source === nodeId) related.add(edge.target);
    if (edge.target === nodeId) related.add(edge.source);
  });
  return Array.from(related);
}
