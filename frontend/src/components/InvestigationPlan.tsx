import { CheckCircle2, Circle, ListChecks } from 'lucide-react';
import type { InvestigationPlan as InvestigationPlanType } from '../types/investigation';
import { formatCategory } from '../lib/format';

interface InvestigationPlanProps {
  plan: InvestigationPlanType;
  investigatedCategories: Set<string>;
}

export default function InvestigationPlan({ plan, investigatedCategories }: InvestigationPlanProps) {
  return (
    <section className="rounded-lg border border-slate-800 bg-slate-900/40">
      <div className="flex items-center gap-2 border-b border-slate-800 px-4 py-3">
        <ListChecks size={14} className="text-amber-400" />
        <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-300">Investigation Plan</h2>
      </div>

      <div className="px-4 py-3.5">
        <p className="text-[13px] leading-relaxed text-slate-400">{plan.goal}</p>

        <ol className="mt-4 space-y-3 border-l border-slate-800 pl-4">
          {plan.investigation_plan.map((step) => {
            const done = investigatedCategories.has(step.check);
            return (
              <li key={step.id} className="relative">
                <span
                  className={`absolute -left-[21px] top-0.5 flex h-3.5 w-3.5 items-center justify-center rounded-full ${
                    done ? 'text-emerald-400' : 'text-slate-700'
                  }`}
                >
                  {done ? <CheckCircle2 size={14} /> : <Circle size={14} />}
                </span>
                <p className="text-[12.5px] font-medium text-slate-200">{formatCategory(step.check)}</p>
                <p className="mt-0.5 text-[12px] leading-relaxed text-slate-500">{step.reason}</p>
                <p className="mt-1 font-mono text-[11px] text-slate-600">&ldquo;{step.search_query}&rdquo;</p>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}
