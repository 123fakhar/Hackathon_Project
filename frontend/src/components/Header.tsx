import { Link } from 'react-router-dom';
import { GanttChartSquare } from 'lucide-react';

interface HeaderProps {
  onNewInvestigation?: () => void;
}

export default function Header({ onNewInvestigation }: HeaderProps) {
  return (
    <header className="border-b border-slate-800/80 bg-[#0a0c10]/95 backdrop-blur supports-[backdrop-filter]:bg-[#0a0c10]/80 sticky top-0 z-30">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-3.5">
        <Link to="/" className="flex items-center gap-2.5 group">
          <span className="flex h-8 w-8 items-center justify-center rounded-md bg-amber-500/10 border border-amber-500/30 text-amber-400 group-hover:bg-amber-500/15 transition-colors">
            <GanttChartSquare size={17} strokeWidth={2} />
          </span>
          <span className="flex flex-col leading-none">
            <span className="font-semibold tracking-tight text-slate-100 text-[15px]">
              DecisionForge
            </span>
            <span className="text-[10.5px] uppercase tracking-[0.14em] text-slate-500 font-mono">
              Decision Validation Agent
            </span>
          </span>
        </Link>

        {onNewInvestigation && (
          <button
            type="button"
            onClick={onNewInvestigation}
            className="rounded-md border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-300 transition-colors hover:border-slate-600 hover:bg-slate-800/60"
          >
            New Investigation
          </button>
        )}
      </div>
    </header>
  );
}
