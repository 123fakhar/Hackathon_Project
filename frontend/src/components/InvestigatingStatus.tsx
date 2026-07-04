import { Loader2 } from 'lucide-react';
import type { InvestigationEventName } from '../types/investigation';

const EVENT_LABELS: Partial<Record<InvestigationEventName, string>> = {
  plan_created: 'Planning the investigation scope\u2026',
  retrieval_started: 'Searching enterprise records\u2026',
  evidence_found: 'Reviewing retrieved documents\u2026',
  evaluator_update: 'Weighing the evidence just retrieved\u2026',
  retrieval_requested: 'Evaluator requested another search\u2026',
  graph_update: 'Updating the reasoning graph\u2026',
  decision_ready: 'Drafting the final recommendation\u2026',
  ticket_created: 'Filing the follow-up ticket\u2026',
  memo_created: 'Writing the executive memo\u2026',
};

interface InvestigatingStatusProps {
  /** Most recent event name reported by the live SSE stream; null before the first event arrives. */
  lastEvent: InvestigationEventName | null;
  step?: number | null;
}

export default function InvestigatingStatus({ lastEvent, step }: InvestigatingStatusProps) {
  const label = (lastEvent && EVENT_LABELS[lastEvent]) ?? 'Starting the investigation\u2026';
  const showStep =
    step != null &&
    (lastEvent === 'retrieval_started' ||
      lastEvent === 'evidence_found' ||
      lastEvent === 'evaluator_update' ||
      lastEvent === 'graph_update');

  return (
    <div className="flex items-center gap-2.5 rounded-md border border-slate-800 bg-slate-900/40 px-4 py-3">
      <Loader2 size={15} className="shrink-0 animate-spin text-amber-400" />
      <p className="font-mono text-[12.5px] text-slate-400">
        {label}
        {showStep && <span className="text-slate-600"> (step {step})</span>}
      </p>
    </div>
  );
}
