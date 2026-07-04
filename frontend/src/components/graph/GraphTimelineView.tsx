import type { FeedStepData } from '../LiveInvestigationFeed';
import type { InvestigationGraph } from '../../types/graph';
import { formatCategory } from '../../lib/format';

interface GraphTimelineViewProps {
  steps: FeedStepData[];
  graph: InvestigationGraph;
  onSelectNode?: (nodeId: string) => void;
}

export default function GraphTimelineView({ steps, graph, onSelectNode }: GraphTimelineViewProps) {
  const decisionNode = graph.nodes.find((node) => node.type === 'decision');

  return (
    <div className="space-y-4">
      {steps.map((step) => (
        <section
          key={step.step_number}
          className="rounded-lg border border-slate-800 bg-slate-900/40 p-4"
        >
          <header className="flex flex-wrap items-center gap-2">
            <span className="rounded bg-amber-500/15 px-2 py-0.5 font-mono text-[11px] text-amber-300">
              Step {step.step_number}
            </span>
            {step.category && (
              <span className="text-[11px] text-slate-500">{formatCategory(step.category)}</span>
            )}
          </header>

          <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            <TimelineCard title="Question" body={step.query} />
            <TimelineCard title="Search" body={step.query} />
            <TimelineCard
              title="Evidence"
              body={
                step.documents_found.length > 0
                  ? step.documents_found.map((doc) => doc.id).join(', ')
                  : 'No documents retrieved'
              }
              onClick={
                step.documents_found[0] && onSelectNode
                  ? () => onSelectNode(step.documents_found[0].id)
                  : undefined
              }
            />
            <TimelineCard
              title="Finding"
              body={step.observation ?? step.evidence_summary ?? 'Pending evaluation'}
            />
          </div>

          {step.reasoning && (
            <p className="mt-3 text-[12px] leading-relaxed text-slate-400">
              <span className="font-medium text-slate-300">Why: </span>
              {step.reasoning}
            </p>
          )}

          {step.missing_evidence && step.missing_evidence.length > 0 && (
            <ul className="mt-3 space-y-1">
              {step.missing_evidence.map((gap) => (
                <li key={gap} className="text-[12px] text-orange-200/90">
                  Gap: {gap}
                </li>
              ))}
            </ul>
          )}
        </section>
      ))}

      {decisionNode && (
        <section className="rounded-lg border border-blue-500/30 bg-blue-950/20 p-4">
          <p className="text-[10px] font-semibold uppercase tracking-wide text-blue-300">Decision</p>
          <p className="mt-1 text-lg font-semibold text-blue-50">{decisionNode.label}</p>
          <p className="mt-2 text-[12px] text-slate-400">{decisionNode.summary}</p>
        </section>
      )}
    </div>
  );
}

function TimelineCard({
  title,
  body,
  onClick,
}: {
  title: string;
  body: string;
  onClick?: () => void;
}) {
  const className =
    'rounded-md border border-slate-800 bg-black/20 px-3 py-2 text-left transition-colors hover:border-slate-600';
  const content = (
    <>
      <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">{title}</p>
      <p className="mt-1 text-[12px] leading-relaxed text-slate-300">{body}</p>
    </>
  );

  if (onClick) {
    return (
      <button type="button" onClick={onClick} className={className}>
        {content}
      </button>
    );
  }

  return <div className={className}>{content}</div>;
}
