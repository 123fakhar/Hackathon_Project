import { CheckCircle2 } from 'lucide-react';
import type { InvestigationSummary as InvestigationSummaryType } from '../types/investigation';
import { decisionStyle } from '../lib/format';

interface InvestigationSummaryProps {
  summary: InvestigationSummaryType;
  outcome: string;
}

function plural(count: number, noun: string): string {
  return `${count} ${noun}${count === 1 ? '' : 's'}`;
}

export default function InvestigationSummary({ summary, outcome }: InvestigationSummaryProps) {
  const style = decisionStyle(summary.decision);

  const checklist = [
    'Planned investigation',
    `Performed ${plural(summary.searches_performed, 'retrieval round')}`,
    `Retrieved ${plural(summary.documents_retrieved, 'document')}`,
    `Used ${plural(summary.evidence_used, 'document')} as evidence`,
  ];

  return (
    <section className="rounded-lg border border-slate-800 bg-slate-900/40">
      <div className="border-b border-slate-800 px-5 py-3.5">
        <h2 className="text-sm font-semibold text-slate-200">Investigation Summary</h2>
      </div>

      <div className="p-5">
        <ul className="space-y-2.5">
          {checklist.map((line) => (
            <li key={line} className="flex items-start gap-2 text-[13px] text-slate-300">
              <CheckCircle2 size={15} className="mt-0.5 shrink-0 text-emerald-400" />
              {line}
            </li>
          ))}

          <li className="flex items-start gap-2 text-[13px] text-slate-300">
            <CheckCircle2 size={15} className="mt-0.5 shrink-0 text-emerald-400" />
            <div className="min-w-0">
              <span>Could not find:</span>
              {summary.missing_evidence.length > 0 ? (
                <ul className="mt-1.5 space-y-1">
                  {summary.missing_evidence.map((gap, index) => (
                    <li key={index} className="flex gap-2 text-[12.5px] leading-relaxed text-amber-200/80">
                      <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-amber-500/60" />
                      {gap}
                    </li>
                  ))}
                </ul>
              ) : (
                <span className="ml-1 text-slate-500">Nothing — all expected evidence was found.</span>
              )}
            </div>
          </li>
        </ul>

        <div className="mt-5 border-t border-slate-800 pt-4">
          <div className="flex flex-wrap items-baseline gap-x-2">
            <span className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Decision:</span>
            <span className="inline-flex items-center gap-1.5">
              <span className={`h-2 w-2 rounded-full ${style.dotClass}`} />
              <span className={`text-[14px] font-semibold ${style.textClass}`}>{summary.decision}</span>
            </span>
          </div>

          {outcome && (
            <div className="mt-3">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Reason:</p>
              <p className="mt-1 text-[13px] leading-relaxed text-slate-300">{outcome}</p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
