import { memo } from 'react';
import { BaseEdge, EdgeLabelRenderer, getBezierPath, type EdgeProps } from '@xyflow/react';
import type { ReasoningEdgeData } from '../../lib/graphLayout';

function ReasoningEdgeComponent({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  style,
  data,
  markerEnd,
}: EdgeProps) {
  const edgeData = data as ReasoningEdgeData | undefined;
  const [edgePath, labelX, labelY] = getBezierPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
    sourcePosition,
    targetPosition,
  });

  const weight = edgeData?.weight ?? 0.5;
  const dimmed = edgeData?.dimmed;
  const highlighted = edgeData?.highlighted;
  const mergedStyle = {
    ...style,
    opacity: dimmed ? 0.12 : highlighted ? 1 : (style?.opacity as number | undefined) ?? 0.7,
    strokeWidth: highlighted
      ? ((style?.strokeWidth as number | undefined) ?? 2) + 1
      : style?.strokeWidth,
  };

  const tooltip =
    edgeData?.tooltip ??
    `${edgeData?.edgeType ?? 'link'}\nConfidence: ${Math.round(weight * 100)}%`;

  return (
    <>
      <BaseEdge id={id} path={edgePath} markerEnd={markerEnd} style={mergedStyle} />
      <EdgeLabelRenderer>
        <div
          style={{
            position: 'absolute',
            transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
            pointerEvents: 'all',
          }}
          className="rounded border border-slate-700/80 bg-slate-950/90 px-1.5 py-0.5 text-[9px] text-slate-400 opacity-0 transition-opacity hover:opacity-100"
          title={tooltip}
          aria-label={tooltip}
        >
          {Math.round(weight * 100)}%
        </div>
      </EdgeLabelRenderer>
    </>
  );
}

export default memo(ReasoningEdgeComponent);
