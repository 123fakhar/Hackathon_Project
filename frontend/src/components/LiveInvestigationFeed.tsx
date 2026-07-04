import type { ReactNode } from 'react';
import { ArrowDown, CircleCheck, Loader2, Radio, TriangleAlert } from 'lucide-react';
import type { EnterpriseDocument } from '../types/investigation';
import { formatCategory } from '../lib/format';
import EvidenceCards from './EvidenceCards';

/**
 * A step is rendered as soon as retrieval starts for it; `documents_found`
 * fills in once retrieval completes, and `reasoning`/`evidence_summary`/
 * `missing_evidence`/`continued` fill in once evaluation completes. This
 * looser shape (vs. requiring the full `StepRecord`) is what lets the feed
 * grow field-by-field as SSE events arrive instead of only appearing once an
 * entire investigation has finished. A finished `StepRecord[]` satisfies this
 * shape too, since every field on it is always populated.
 */
export interface FeedStepData {
  step_number: number;
  query: string;
  category: string | null;
  documents_found: EnterpriseDocument[];
  observation?: string;
  reasoning?: string;
  hypothesis?: string;
  next_investigation?: string | null;
  evidence_summary?: string;
  missing_evidence?: string[];
  continued?: boolean;
}

interface LiveInvestigationFeedProps {
  steps: FeedStepData[];
  /** Rendered as a trailing row, e.g. a "still searching" indicator while the stream is open. */
  trailing?: ReactNode;
}

export default function LiveInvestigationFeed({ steps, trailing }: LiveInvestigationFeedProps) {
  return (
    <section className="rounded-lg border border-slate-800 bg-slate-900/40">
      <div className="flex items-center justify-between border-b border-slate-800 px-5 py-3.5">
        <div className="flex items-center gap-2">
          <Radio size={15} className={trailing ? 'animate-pulse text-amber-400' : 'text-amber-400'} />
          <h2 className="text-sm font-semibold text-slate-200">Investigation Feed</h2>
        </div>
        <span className="font-mono text-[11px] text-slate-600">
          {steps.length} step{steps.length === 1 ? '' : 's'}
        </span>
      </div>

      <div className="divide-y divide-slate-800/70">
        {steps.length === 0 && !trailing && (
          <p className="px-5 py-6 text-center text-xs text-slate-600">
            The feed will populate once retrieval begins.
          </p>
        )}

        {steps.map((step) => (
          <FeedStep key={step.step_number} step={step} />
        ))}

        {trailing && <div className="px-5 py-4">{trailing}</div>}
      </div>
    </section>
  );
}

function FeedStep({ step }: { step: FeedStepData }) {
  const evaluated = step.observation !== undefined || step.reasoning !== undefined;

  return (
    <div className="animate-[fadein_0.3s_ease-out] px-5 py-4">
      <div className="flex flex-wrap items-center gap-2">
        <span className="flex h-5 w-5 items-center justify-center rounded-full bg-slate-800 font-mono text-[10px] text-slate-300">
          {step.step_number}
        </span>
        <span className="rounded border border-slate-700 px-1.5 py-0.5 text-[9.5px] uppercase tracking-wide text-slate-400">
          {formatCategory(step.category)}
        </span>
        <p className="text-[12.5px] text-slate-400">
          Searched: <span className="text-slate-300">&ldquo;{step.query}&rdquo;</span>
        </p>
      </div>

      <div className="mt-3">
        <EvidenceCards documents={step.documents_found} />
      </div>

      {evaluated ? (
        <>
          <div className="mt-3 space-y-2.5 rounded-md border border-slate-800/80 bg-black/20 px-3 py-2.5">
            {step.observation && (
              <FeedField label="Observation" value={step.observation} />
            )}
            {step.reasoning && (
              <FeedField label="Reasoning" value={step.reasoning} />
            )}
            {step.hypothesis && (
              <FeedField label="Hypothesis" value={step.hypothesis} tone="muted" />
            )}
            {step.continued && step.next_investigation && (
              <FeedField label="Next investigation" value={step.next_investigation} tone="accent" />
            )}
            {!step.observation && step.evidence_summary && (
              <FeedField label="Evidence" value={step.evidence_summary} tone="muted" />
            )}
          </div>

          {step.missing_evidence && step.missing_evidence.length > 0 && (
            <div className="mt-2.5 rounded-md border border-amber-500/25 bg-amber-500/[0.05] px-3 py-2.5">
              <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-amber-400">
                <TriangleAlert size={12} />
                Gap noticed
              </p>
              <ul className="mt-1.5 space-y-1">
                {step.missing_evidence.map((gap, index) => (
                  <li key={index} className="text-[12px] leading-relaxed text-amber-200/80">
                    {gap}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="mt-2.5 flex items-center gap-1.5 text-[11px] font-medium">
            {step.continued ? (
              <span className="flex items-center gap-1 text-amber-400">
                <ArrowDown size={12} />
                Continuing investigation
              </span>
            ) : (
              <span className="flex items-center gap-1 text-emerald-400">
                <CircleCheck size={12} />
                Evidence sufficient
              </span>
            )}
          </div>
        </>
      ) : (
        <div className="mt-3 flex items-center gap-2 rounded-md border border-slate-800/80 bg-black/20 px-3 py-2.5 text-[12px] text-slate-500">
          <Loader2 size={12} className="animate-spin text-amber-400" />
          Evaluating evidence&hellip;
        </div>
      )}
    </div>
  );
}

function FeedField({
  label,
  value,
  tone = 'default',
}: {
  label: string;
  value: string;
  tone?: 'default' | 'muted' | 'accent';
}) {
  const labelClass =
    tone === 'accent'
      ? 'text-amber-400'
      : tone === 'muted'
        ? 'text-slate-500'
        : 'text-slate-300';
  const valueClass =
    tone === 'accent'
      ? 'text-amber-200/90'
      : tone === 'muted'
        ? 'text-slate-500'
        : 'text-slate-400';

  return (
    <div>
      <p className={`text-[10.5px] font-semibold uppercase tracking-wide ${labelClass}`}>{label}</p>
      <p className={`mt-0.5 text-[12px] leading-relaxed ${valueClass}`}>{value}</p>
    </div>
  );
}
