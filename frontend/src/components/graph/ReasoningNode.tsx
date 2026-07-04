import { memo } from 'react';
import { Handle, Position, type NodeProps } from '@xyflow/react';
import type { ReasoningNodeData } from '../../lib/graphLayout';
import { NODE_TYPE_COLORS, formatNodeType } from './graphStyles';

function ReasoningNodeComponent({ data, selected }: NodeProps) {
  const nodeData = data as ReasoningNodeData;
  const graphNode = nodeData.graphNode;
  const colors = NODE_TYPE_COLORS[graphNode.type];
  const dimmed = nodeData.dimmed;
  const highlighted = nodeData.highlighted;
  const highContrast = nodeData.highContrast;

  const confidencePct =
    graphNode.confidence != null ? Math.round(graphNode.confidence * 100) : null;
  const round = graphNode.round ?? graphNode.step;

  return (
    <div
      role="button"
      tabIndex={0}
      aria-label={`${formatNodeType(graphNode.type)}: ${graphNode.label}`}
      className={`min-w-[180px] max-w-[280px] rounded-lg border px-3 py-2 shadow-lg transition-all duration-200 ${
        colors.bg
      } ${colors.border} ${highContrast ? 'ring-1 ring-white/30' : ''} ${
        selected || highlighted ? 'ring-2 ring-amber-400/90 shadow-amber-500/20' : ''
      } ${dimmed ? 'opacity-20' : 'opacity-100'} ${
        nodeData.isNew ? 'animate-[fadein_0.45s_ease-out]' : ''
      } ${graphNode.type === 'finding' && nodeData.isNew ? 'animate-[fadein_0.55s_ease-out]' : ''}`}
    >
      <Handle type="target" position={Position.Top} className="!h-2 !w-2 !border-slate-500 !bg-slate-300" />

      <div className="flex items-start justify-between gap-2">
        <span className={`rounded px-1.5 py-0.5 text-[9px] uppercase tracking-wide ${colors.chip}`}>
          {formatNodeType(graphNode.type)}
        </span>
        {round != null && (graphNode.type === 'question' || graphNode.type === 'search') && (
          <span
            className="rounded bg-black/30 px-1.5 py-0.5 font-mono text-[9px] text-amber-300"
            title={graphNode.search_query ?? graphNode.summary ?? graphNode.reasoning ?? ''}
          >
            Round {round}
          </span>
        )}
      </div>

      <p className={`mt-1.5 text-[12px] font-semibold leading-snug ${colors.text}`}>
        {graphNode.title ?? graphNode.label}
      </p>

      {graphNode.type === 'finding' && (
        <div className={`mt-1 space-y-0.5 text-[10px] ${colors.text}`}>
          {confidencePct != null && <p className="font-mono">{confidencePct}% confidence</p>}
          {(graphNode.support_count ?? 0) > 0 && (
            <p>Supported by {graphNode.support_count} document(s)</p>
          )}
        </div>
      )}

      {graphNode.type === 'gap' && graphNode.gap_kind && (
        <p className={`mt-1 text-[10px] ${colors.text}`}>{graphNode.gap_kind}</p>
      )}

      {graphNode.type === 'decision' && (
        <div className={`mt-1 space-y-1 text-[10px] ${colors.text}`}>
          {confidencePct != null && <p className="font-mono">Confidence {confidencePct}%</p>}
          {graphNode.blockers && graphNode.blockers.length > 0 && (
            <div>
              <p className="font-semibold uppercase tracking-wide opacity-80">Primary blockers</p>
              <ul className="mt-0.5 list-disc pl-4">
                {graphNode.blockers.slice(0, 4).map((blocker) => (
                  <li key={blocker}>{blocker}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {graphNode.type === 'question' && graphNode.reasoning && (
        <p className={`mt-1 line-clamp-3 text-[10px] leading-relaxed ${colors.text} opacity-90`}>
          {graphNode.reasoning}
        </p>
      )}

      {graphNode.document_id && graphNode.type !== 'finding' && graphNode.type !== 'decision' && (
        <p className="mt-1 font-mono text-[10px] text-slate-400">{graphNode.document_id}</p>
      )}

      <Handle type="source" position={Position.Bottom} className="!h-2 !w-2 !border-slate-500 !bg-slate-300" />
    </div>
  );
}

export default memo(ReasoningNodeComponent);
