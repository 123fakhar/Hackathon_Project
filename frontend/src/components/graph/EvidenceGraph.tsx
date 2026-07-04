import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Background,
  Controls,
  MiniMap,
  Panel,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
  type Edge,
  type Node,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { toPng } from 'html-to-image';
import { Download, ImageDown, Maximize2 } from 'lucide-react';
import type { InvestigationGraph } from '../../types/graph';
import {
  collectHighlightChain,
  enrichInvestigationGraph,
  sortNodesForReveal,
  STAGE_LABELS,
} from '../../lib/graphAnalytics';
import {
  layoutInvestigationGraph,
  type ReasoningEdgeData,
  type ReasoningNodeData,
} from '../../lib/graphLayout';
import type { FeedStepData } from '../LiveInvestigationFeed';
import ReasoningNode from './ReasoningNode';
import ReasoningEdge from './ReasoningEdge';
import GraphNodePanel from './GraphNodePanel';
import GraphStatisticsPanel from './GraphStatisticsPanel';
import GraphTimelineView from './GraphTimelineView';

const nodeTypes = { reasoning: ReasoningNode };
const edgeTypes = { reasoning: ReasoningEdge };

type GraphViewMode = 'graph' | 'timeline';

interface EvidenceGraphProps {
  graph: InvestigationGraph | null;
  steps?: FeedStepData[];
  isLive?: boolean;
}

function EvidenceGraphInner({ graph, steps = [], isLive = false }: EvidenceGraphProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const previousNodeIdsRef = useRef<Set<string>>(new Set());
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [hoveredNodeId, setHoveredNodeId] = useState<string | null>(null);
  const [visibleNodeIds, setVisibleNodeIds] = useState<Set<string>>(new Set());
  const [viewMode, setViewMode] = useState<GraphViewMode>('graph');
  const [highContrast, setHighContrast] = useState(false);
  const { fitView } = useReactFlow();

  const enrichedGraph = useMemo(
    () => (graph ? enrichInvestigationGraph(graph) : null),
    [graph],
  );

  useEffect(() => {
    if (!enrichedGraph) {
      setVisibleNodeIds(new Set());
      return;
    }

    if (!isLive) {
      setVisibleNodeIds(new Set(enrichedGraph.nodes.map((node) => node.id)));
      return;
    }

    setVisibleNodeIds((prev) => {
      if (prev.size > 0) return prev;
      const first = sortNodesForReveal(enrichedGraph.nodes).slice(0, 1);
      return new Set(first.map((node) => node.id));
    });

    const timer = window.setInterval(() => {
      setVisibleNodeIds((prev) => {
        const ordered = sortNodesForReveal(enrichedGraph.nodes);
        const pending = ordered.filter((node) => !prev.has(node.id));
        if (pending.length === 0) return prev;
        const next = new Set(prev);
        pending.slice(0, 2).forEach((node) => next.add(node.id));
        return next;
      });
    }, 220);

    return () => window.clearInterval(timer);
  }, [enrichedGraph?.nodes.length, isLive]);

  const highlightIds = useMemo(() => {
    if (!hoveredNodeId || !enrichedGraph) return null;
    return collectHighlightChain(hoveredNodeId, enrichedGraph.edges);
  }, [hoveredNodeId, enrichedGraph]);

  const layout = useMemo(() => {
    if (!enrichedGraph) {
      return {
        nodes: [] as Node<ReasoningNodeData>[],
        edges: [] as Edge<ReasoningEdgeData>[],
        stageBands: [] as Array<{ y: number; label: string }>,
      };
    }

    const base = layoutInvestigationGraph(enrichedGraph.nodes, enrichedGraph.edges, {
      previousNodeIds: previousNodeIdsRef.current,
      visibleNodeIds,
    });

    previousNodeIdsRef.current = new Set(enrichedGraph.nodes.map((node) => node.id));

    const nodes = base.nodes.map((node) => ({
      ...node,
      data: {
        ...node.data,
        dimmed: highlightIds ? !highlightIds.has(node.id) : false,
        highlighted: highlightIds ? highlightIds.has(node.id) && node.id === hoveredNodeId : false,
        highContrast,
      },
    }));

    const edges: Edge<ReasoningEdgeData>[] = base.edges.map((edge) => {
      const edgeData = edge.data ?? { edgeType: 'supports' as const, weight: 0.5 };
      return {
        ...edge,
        data: {
          ...edgeData,
          dimmed:
            highlightIds != null &&
            !(highlightIds.has(edge.source) && highlightIds.has(edge.target)),
          highlighted:
            highlightIds != null &&
            highlightIds.has(edge.source) &&
            highlightIds.has(edge.target),
        },
      };
    });

    return { nodes, edges, stageBands: base.stageBands };
  }, [enrichedGraph, visibleNodeIds, highlightIds, hoveredNodeId, highContrast]);

  useEffect(() => {
    if (layout.nodes.length === 0 || viewMode !== 'graph') return;
    const timer = window.setTimeout(() => {
      fitView({ padding: 0.14, duration: isLive ? 300 : 0 });
    }, 50);
    return () => window.clearTimeout(timer);
  }, [fitView, isLive, layout.nodes.length, viewMode]);

  const selectedNode = useMemo(
    () => enrichedGraph?.nodes.find((node) => node.id === selectedNodeId) ?? null,
    [enrichedGraph, selectedNodeId],
  );

  const onNodeClick = useCallback((_: React.MouseEvent, node: Node) => {
    setSelectedNodeId(node.id);
  }, []);

  const onNodeMouseEnter = useCallback((_: React.MouseEvent, node: Node) => {
    setHoveredNodeId(node.id);
  }, []);

  const onNodeMouseLeave = useCallback(() => {
    setHoveredNodeId(null);
  }, []);

  const exportJson = useCallback(() => {
    if (!graph) return;
    const blob = new Blob([JSON.stringify(graph, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = 'graph.json';
    anchor.click();
    URL.revokeObjectURL(url);
  }, [graph]);

  const exportPng = useCallback(async () => {
    const viewport = containerRef.current?.querySelector('.react-flow__viewport') as HTMLElement | null;
    if (!viewport) return;
    const dataUrl = await toPng(viewport, {
      backgroundColor: '#0a0c10',
      pixelRatio: 2,
    });
    const anchor = document.createElement('a');
    anchor.href = dataUrl;
    anchor.download = 'evidence-graph.png';
    anchor.click();
  }, []);

  if (!graph || graph.nodes.length === 0) {
    return (
      <div className="flex min-h-[420px] items-center justify-center rounded-lg border border-slate-800 bg-slate-900/40">
        <p className="text-sm text-slate-500">
          The reasoning graph will build live as the investigation progresses.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-200">Evidence &amp; Reasoning Graph</h2>
          <p className="mt-0.5 text-[12px] text-slate-500">
            Follow the causal chain from proposal to recommendation
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-md border border-slate-700 p-0.5">
            <button
              type="button"
              onClick={() => setViewMode('graph')}
              className={`rounded px-3 py-1 text-[12px] ${
                viewMode === 'graph' ? 'bg-slate-700 text-slate-100' : 'text-slate-500'
              }`}
            >
              Graph View
            </button>
            <button
              type="button"
              onClick={() => setViewMode('timeline')}
              className={`rounded px-3 py-1 text-[12px] ${
                viewMode === 'timeline' ? 'bg-slate-700 text-slate-100' : 'text-slate-500'
              }`}
            >
              Timeline View
            </button>
          </div>
          <button
            type="button"
            onClick={() => setHighContrast((prev) => !prev)}
            className="rounded-md border border-slate-700 px-3 py-1.5 text-[12px] text-slate-300 hover:bg-slate-800"
          >
            {highContrast ? 'Standard contrast' : 'High contrast'}
          </button>
          <button
            type="button"
            onClick={() => fitView({ padding: 0.14, duration: 300 })}
            className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 px-3 py-1.5 text-[12px] text-slate-300 hover:bg-slate-800"
          >
            <Maximize2 size={14} />
            Fit to screen
          </button>
          <button
            type="button"
            onClick={exportJson}
            className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 px-3 py-1.5 text-[12px] text-slate-300 hover:bg-slate-800"
          >
            <Download size={14} />
            graph.json
          </button>
          <button
            type="button"
            onClick={() => void exportPng()}
            className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 px-3 py-1.5 text-[12px] text-slate-300 hover:bg-slate-800"
          >
            <ImageDown size={14} />
            PNG
          </button>
        </div>
      </div>

      <GraphStatisticsPanel statistics={graph.statistics} />

      {viewMode === 'timeline' ? (
        <GraphTimelineView
          steps={steps}
          graph={enrichedGraph ?? graph}
          onSelectNode={(nodeId) => {
            setViewMode('graph');
            setSelectedNodeId(nodeId);
          }}
        />
      ) : (
        <div className="flex min-h-[620px] overflow-hidden rounded-lg border border-slate-800 bg-[#0a0c10]">
          <div ref={containerRef} className="relative min-w-0 flex-1">
            <ReactFlow
              nodes={layout.nodes}
              edges={layout.edges}
              nodeTypes={nodeTypes}
              edgeTypes={edgeTypes}
              onNodeClick={onNodeClick}
              onNodeMouseEnter={onNodeMouseEnter}
              onNodeMouseLeave={onNodeMouseLeave}
              nodesDraggable={false}
              nodesConnectable={false}
              elementsSelectable
              proOptions={{ hideAttribution: true }}
              minZoom={0.05}
              maxZoom={1.8}
              onlyRenderVisibleElements
            >
              <Background gap={18} size={1} color="#1e293b" />
              {layout.stageBands.map((band) => (
                <Panel
                  key={band.label}
                  position="top-left"
                  style={{ top: band.y + 8, left: 8, pointerEvents: 'none' }}
                >
                  <span className="rounded bg-slate-900/80 px-2 py-0.5 text-[10px] uppercase tracking-wide text-slate-500">
                    {band.label}
                  </span>
                </Panel>
              ))}
              <MiniMap
                nodeColor={(node) => {
                  const type = (node.data as ReasoningNodeData).graphNode.type;
                  if (type === 'proposal') return '#3b82f6';
                  if (type === 'decision') return '#1e3a8a';
                  if (type === 'finding') return '#10b981';
                  if (type === 'gap') return '#f97316';
                  if (type === 'question') return '#8b5cf6';
                  if (type === 'search') return '#38bdf8';
                  return '#64748b';
                }}
                maskColor="rgba(10, 12, 16, 0.75)"
              />
              <Controls showInteractive={false} />
            </ReactFlow>
            {isLive && (
              <div className="pointer-events-none absolute left-3 top-3 rounded-md border border-amber-500/30 bg-amber-500/10 px-2 py-1 text-[10px] font-medium uppercase tracking-wide text-amber-300">
                Building live ({visibleNodeIds.size}/{graph.nodes.length})
              </div>
            )}
          </div>

          {selectedNode && enrichedGraph && (
            <GraphNodePanel
              node={selectedNode}
              edges={enrichedGraph.edges}
              allNodes={enrichedGraph.nodes}
              onClose={() => setSelectedNodeId(null)}
              onSelectNode={setSelectedNodeId}
            />
          )}
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        {STAGE_LABELS.map((label) => (
          <span
            key={label}
            className="rounded border border-slate-700 px-2 py-0.5 text-[10px] text-slate-400"
          >
            {label}
          </span>
        ))}
      </div>
    </div>
  );
}

function EvidenceGraph(props: EvidenceGraphProps) {
  return (
    <ReactFlowProvider>
      <EvidenceGraphInner {...props} />
    </ReactFlowProvider>
  );
}

export default memo(EvidenceGraph);
