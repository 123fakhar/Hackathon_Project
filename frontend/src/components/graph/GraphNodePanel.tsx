import { AlertTriangle, X } from 'lucide-react';
import type { GraphEdge, GraphNode } from '../../types/graph';
import { formatCategory } from '../../lib/format';
import { isEvidenceType } from '../../lib/graphAnalytics';
import { relatedNodeIds } from '../../lib/graphLayout';
import { formatNodeType, NODE_TYPE_COLORS } from './graphStyles';

interface GraphNodePanelProps {
  node: GraphNode;
  edges: GraphEdge[];
  allNodes: GraphNode[];
  onClose: () => void;
  onSelectNode: (nodeId: string) => void;
}

export default function GraphNodePanel({
  node,
  edges,
  allNodes,
  onClose,
  onSelectNode,
}: GraphNodePanelProps) {
  const colors = NODE_TYPE_COLORS[node.type];
  const nodesById = new Map(allNodes.map((item) => [item.id, item]));
  const relatedIds = relatedNodeIds(node.id, edges);
  const related = allNodes.filter((candidate) => relatedIds.includes(candidate.id));
  const incoming = edges.filter((edge) => edge.target === node.id);

  const relatedFindings = related.filter((item) => item.type === 'finding');
  const relatedPolicies = related.filter((item) => item.type === 'policy');
  const relatedEvidence = related.filter((item) => isEvidenceType(item.type));

  const contradictionEdges = edges.filter(
    (edge) =>
      edge.type === 'contradicts' &&
      (edge.source === node.id || edge.target === node.id),
  );

  const supportEdges = incoming.filter((edge) => edge.type === 'supports');
  const avgConfidence =
    supportEdges.length > 0
      ? supportEdges.reduce((sum, edge) => sum + edge.weight, 0) / supportEdges.length
      : node.confidence;

  return (
    <aside className="flex h-full w-[360px] shrink-0 flex-col border-l border-slate-800 bg-slate-950/95">
      <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">Node detail</p>
          <p className={`mt-0.5 text-sm font-semibold ${colors.text}`}>{node.title ?? node.label}</p>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-md p-1 text-slate-500 hover:bg-slate-800 hover:text-slate-300"
          aria-label="Close panel"
        >
          <X size={16} />
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto px-4 py-4 text-[12px]">
        <section>
          <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">Type</p>
          <p className="mt-1 capitalize text-slate-300">{formatNodeType(node.type)}</p>
        </section>

        {node.reasoning && (
          <section>
            <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">
              Why this investigation?
            </p>
            <p className="mt-1 leading-relaxed text-violet-200/90">{node.reasoning}</p>
          </section>
        )}

        {node.summary && (
          <section>
            <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">Summary</p>
            <p className="mt-1 leading-relaxed text-slate-400">{node.summary}</p>
          </section>
        )}

        {isEvidenceType(node.type) && (
          <section className="space-y-3 rounded-md border border-slate-800 bg-black/20 p-3">
            <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">
              Evidence explanation
            </p>
            {node.title && (
              <div>
                <p className="text-[10px] uppercase tracking-wide text-slate-600">Document title</p>
                <p className="mt-0.5 text-slate-200">{node.title}</p>
              </div>
            )}
            {node.category && (
              <div>
                <p className="text-[10px] uppercase tracking-wide text-slate-600">Document type</p>
                <p className="mt-0.5 text-slate-300">{formatCategory(node.category)}</p>
              </div>
            )}
            {node.document_id && (
              <div>
                <p className="text-[10px] uppercase tracking-wide text-slate-600">Citation ID</p>
                <p className="mt-0.5 font-mono text-slate-200">{node.document_id}</p>
              </div>
            )}
            {avgConfidence != null && (
              <div>
                <p className="text-[10px] uppercase tracking-wide text-slate-600">Confidence</p>
                <p className="mt-0.5 font-mono text-emerald-300">{Math.round(avgConfidence * 100)}%</p>
              </div>
            )}
            <div>
              <p className="text-[10px] uppercase tracking-wide text-slate-600">Why this document matters</p>
              <p className="mt-0.5 leading-relaxed text-slate-400">
                {node.summary ?? 'This document was retrieved because it matched the active investigation query.'}
              </p>
            </div>
          </section>
        )}

        {node.blockers && node.blockers.length > 0 && (
          <section>
            <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">Why this decision</p>
            <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-300">
              {node.blockers.map((blocker) => (
                <li key={blocker}>{blocker}</li>
              ))}
            </ul>
          </section>
        )}

        {node.snippet && (
          <section>
            <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">
              Source text preview
            </p>
            <p className="mt-1 rounded-md border border-slate-800 bg-black/30 p-2 leading-relaxed text-slate-400">
              {node.snippet}
            </p>
          </section>
        )}

        {contradictionEdges.length > 0 && (
          <section className="rounded-md border border-red-500/30 bg-red-500/10 p-3">
            <p className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wide text-red-300">
              <AlertTriangle size={12} />
              Contradiction
            </p>
            {contradictionEdges.map((edge) => {
              const otherId = edge.source === node.id ? edge.target : edge.source;
              const other = nodesById.get(otherId);
              return (
                <div key={`${edge.source}-${edge.target}`} className="mt-2 space-y-1 text-red-100/90">
                  <p>
                    <span className="font-mono">{node.label}</span> conflicts with{' '}
                    <button
                      type="button"
                      className="font-mono underline"
                      onClick={() => onSelectNode(otherId)}
                    >
                      {other?.label ?? otherId}
                    </button>
                  </p>
                  {edge.contradiction_reason && (
                    <p className="text-[11px] leading-relaxed text-red-200/80">{edge.contradiction_reason}</p>
                  )}
                </div>
              );
            })}
          </section>
        )}

        {relatedFindings.length > 0 && (
          <RelatedList title="Related findings" items={relatedFindings} onSelectNode={onSelectNode} />
        )}
        {relatedPolicies.length > 0 && (
          <RelatedList title="Related policies" items={relatedPolicies} onSelectNode={onSelectNode} />
        )}
        {relatedEvidence.length > 0 && !isEvidenceType(node.type) && (
          <RelatedList title="Related evidence" items={relatedEvidence} onSelectNode={onSelectNode} />
        )}
      </div>
    </aside>
  );
}

function RelatedList({
  title,
  items,
  onSelectNode,
}: {
  title: string;
  items: GraphNode[];
  onSelectNode: (nodeId: string) => void;
}) {
  return (
    <section>
      <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">{title}</p>
      <ul className="mt-2 space-y-1">
        {items.map((item) => (
          <li key={item.id}>
            <button
              type="button"
              onClick={() => onSelectNode(item.id)}
              className="w-full rounded-md border border-slate-800 px-2 py-1.5 text-left hover:border-slate-600 hover:bg-slate-900/60"
            >
              <span className="font-mono text-[10px] text-slate-500">{item.id}</span>
              <span className="mt-0.5 block text-slate-300">{item.label}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
