import { CheckSquare, Ticket } from 'lucide-react';
import type { TicketResult } from '../types/investigation';

interface ActionsTakenProps {
  ticket: TicketResult;
  recommendedActions: string[];
}

export default function ActionsTaken({ ticket, recommendedActions }: ActionsTakenProps) {
  return (
    <section className="rounded-lg border border-slate-800 bg-slate-900/40">
      <div className="flex items-center gap-2 border-b border-slate-800 px-5 py-3.5">
        <CheckSquare size={15} className="text-amber-400" />
        <h2 className="text-sm font-semibold text-slate-200">Actions Taken</h2>
      </div>

      <div className="p-5">
        <div className="flex items-center justify-between gap-3 rounded-md border border-emerald-500/25 bg-emerald-500/[0.06] px-4 py-3">
          <div className="flex items-center gap-3">
            <Ticket size={16} className="text-emerald-400" />
            <div>
              <p className="text-[13px] font-medium text-slate-200">Follow-up ticket filed</p>
              <p className="font-mono text-[11px] text-slate-500">
                {ticket.ticket_id} &middot; {ticket.artifact}
              </p>
            </div>
          </div>
          <span className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-1 text-[10.5px] font-medium uppercase tracking-wide text-emerald-400">
            {ticket.status}
          </span>
        </div>

        {recommendedActions.length > 0 && (
          <div className="mt-4">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              Recommended Next Steps
            </p>
            <ul className="mt-2 space-y-2">
              {recommendedActions.map((action, index) => (
                <li
                  key={index}
                  className="flex items-start gap-2.5 rounded-md border border-slate-800 bg-slate-950/40 px-3 py-2.5 text-[13px] leading-relaxed text-slate-300"
                >
                  <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border border-slate-700 font-mono text-[9.5px] text-slate-500">
                    {index + 1}
                  </span>
                  {action}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </section>
  );
}
