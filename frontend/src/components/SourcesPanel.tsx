import { BookMarked } from 'lucide-react';
import type { EnterpriseDocument } from '../types/investigation';
import { formatCategory } from '../lib/format';

interface SourcesPanelProps {
  documents: EnterpriseDocument[];
  citedIds: string[];
}

export default function SourcesPanel({ documents, citedIds }: SourcesPanelProps) {
  const citedSet = new Set(citedIds);
  const sorted = [...documents].sort((a, b) => {
    const aCited = citedSet.has(a.id) ? 0 : 1;
    const bCited = citedSet.has(b.id) ? 0 : 1;
    return aCited - bCited;
  });

  return (
    <section className="rounded-lg border border-slate-800 bg-slate-900/40">
      <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
        <div className="flex items-center gap-2">
          <BookMarked size={14} className="text-amber-400" />
          <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-300">Sources</h2>
        </div>
        <span className="font-mono text-[10.5px] text-slate-600">{documents.length}</span>
      </div>

      <ul className="max-h-[420px] divide-y divide-slate-800/70 overflow-y-auto">
        {sorted.map((doc) => {
          const cited = citedSet.has(doc.id);
          return (
            <li key={doc.id} className="px-4 py-2.5">
              <div className="flex items-center gap-1.5">
                <span className="font-mono text-[10.5px] text-slate-500">{doc.id}</span>
                {cited && (
                  <span className="rounded border border-amber-500/40 bg-amber-500/10 px-1.5 py-0.5 text-[9px] font-medium uppercase tracking-wide text-amber-400">
                    Cited
                  </span>
                )}
              </div>
              <p className="mt-0.5 truncate text-[12.5px] text-slate-300">{doc.title}</p>
              <p className="text-[11px] text-slate-600">{formatCategory(doc.category)}</p>
            </li>
          );
        })}

        {sorted.length === 0 && (
          <li className="px-4 py-6 text-center text-xs text-slate-600">
            No sources retrieved yet.
          </li>
        )}
      </ul>
    </section>
  );
}
