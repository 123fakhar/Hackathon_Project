import { CircleSlash, Gavel, ListChecks, OctagonAlert } from 'lucide-react';
import type { DecisionResult } from '../types/investigation';
import { decisionStyle, formatConfidence } from '../lib/format';

interface DecisionCardProps {
  decision: DecisionResult;
}

export default function DecisionCard({ decision }: DecisionCardProps) {
  const style = decisionStyle(decision.decision);
  const confidencePct = Math.round(decision.confidence <= 1 ? decision.confidence * 100 : decision.confidence);

  return (
    <section className={`rounded-lg border ${style.borderClass} bg-slate-900/40`}>
      <div className="flex items-center gap-2 border-b border-slate-800 px-5 py-3.5">
        <Gavel size={15} className="text-amber-400" />
        <h2 className="text-sm font-semibold text-slate-200">Final Decision</h2>
      </div>

      <div className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <span className={`h-2.5 w-2.5 rounded-full ${style.dotClass}`} />
            <span className={`text-xl font-semibold ${style.textClass}`}>{style.label}</span>
          </div>

          <div className="flex items-center gap-2.5">
            <span className="text-[11px] uppercase tracking-wide text-slate-500">Confidence</span>
            <div className="h-1.5 w-28 overflow-hidden rounded-full bg-slate-800">
              <div
                className={`h-full rounded-full ${style.dotClass}`}
                style={{ width: `${confidencePct}%` }}
              />
            </div>
            <span className="font-mono text-xs text-slate-300">{formatConfidence(decision.confidence)}</span>
          </div>
        </div>

        {decision.outcome && (
          <p className="mt-4 text-[14px] leading-relaxed text-slate-200">{decision.outcome}</p>
        )}

        <div className="mt-4 space-y-2">
          {decision.confidence_explanation && (
            <p className="flex gap-2 text-[12px] leading-relaxed text-slate-500">
              <ListChecks size={13} className="mt-0.5 shrink-0 text-slate-600" />
              <span>
                <span className="font-medium text-slate-400">Why this confidence: </span>
                {decision.confidence_explanation}
              </span>
            </p>
          )}
          {decision.stop_reason && (
            <p className="flex gap-2 text-[12px] leading-relaxed text-slate-500">
              <CircleSlash size={13} className="mt-0.5 shrink-0 text-slate-600" />
              <span>
                <span className="font-medium text-slate-400">Why it stopped: </span>
                {decision.stop_reason}
              </span>
            </p>
          )}
        </div>

        {decision.reasoning.length > 0 && (
          <div className="mt-5">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Reasoning</p>
            <ul className="mt-2 space-y-1.5">
              {decision.reasoning.map((line, index) => (
                <li key={index} className="flex gap-2 text-[13px] leading-relaxed text-slate-300">
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-slate-600" />
                  {line}
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2">
          {decision.evidence_found.length > 0 && (
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-wide text-emerald-500/80">
                Evidence Found
              </p>
              <ul className="mt-2 space-y-1.5">
                {decision.evidence_found.map((line, index) => (
                  <li key={index} className="flex gap-2 text-[12.5px] leading-relaxed text-slate-300">
                    <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-emerald-500/70" />
                    {line}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {decision.evidence_missing.length > 0 && (
            <div>
              <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-amber-500/80">
                <OctagonAlert size={12} />
                Evidence Missing
              </p>
              <ul className="mt-2 space-y-1.5">
                {decision.evidence_missing.map((line, index) => (
                  <li key={index} className="flex gap-2 text-[12.5px] leading-relaxed text-slate-300">
                    <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-amber-500/70" />
                    {line}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {decision.citations.length > 0 && (
          <div className="mt-5">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Citations</p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {decision.citations.map((citation) => (
                <span
                  key={citation}
                  className="rounded border border-amber-500/30 bg-amber-500/10 px-2 py-1 font-mono text-[11px] text-amber-300"
                >
                  {citation}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
