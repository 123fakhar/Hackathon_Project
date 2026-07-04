import { useState } from 'react';
import { ChevronDown, FileStack } from 'lucide-react';
import type { EnterpriseDocument } from '../types/investigation';
import { formatCategory } from '../lib/format';

interface EvidenceCardsProps {
  documents: EnterpriseDocument[];
  citedIds?: string[];
  emptyLabel?: string;
}

export default function EvidenceCards({ documents, citedIds = [], emptyLabel }: EvidenceCardsProps) {
  if (documents.length === 0) {
    return (
      <p className="flex items-center gap-2 rounded-md border border-dashed border-slate-800 px-3 py-2.5 text-xs text-slate-600">
        <FileStack size={13} />
        {emptyLabel ?? 'No matching documents found for this query.'}
      </p>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
      {documents.map((doc) => (
        <EvidenceCard key={doc.id} document={doc} isCited={citedIds.includes(doc.id)} />
      ))}
    </div>
  );
}

function EvidenceCard({ document, isCited }: { document: EnterpriseDocument; isCited: boolean }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div
      className={`rounded-md border px-3.5 py-3 transition-colors ${
        isCited ? 'border-amber-500/40 bg-amber-500/[0.04]' : 'border-slate-800 bg-slate-950/40'
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="font-mono text-[10.5px] text-slate-500">{document.id}</span>
            <span className="rounded border border-slate-700 px-1.5 py-0.5 text-[9.5px] uppercase tracking-wide text-slate-400">
              {formatCategory(document.category)}
            </span>
            {isCited && (
              <span className="rounded border border-amber-500/40 bg-amber-500/10 px-1.5 py-0.5 text-[9.5px] font-medium uppercase tracking-wide text-amber-400">
                Cited
              </span>
            )}
          </div>
          <p className="mt-1.5 truncate text-[13px] font-medium text-slate-200">{document.title}</p>
        </div>
      </div>

      <p className="mt-1.5 text-xs leading-relaxed text-slate-500">{document.summary}</p>

      {document.content && (
        <div className="mt-2">
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-500 hover:text-slate-300"
          >
            <ChevronDown size={12} className={`transition-transform ${expanded ? 'rotate-180' : ''}`} />
            {expanded ? 'Hide source text' : 'View source text'}
          </button>
          {expanded && (
            <p className="mt-2 whitespace-pre-line rounded border border-slate-800/80 bg-black/20 p-2.5 text-[11.5px] leading-relaxed text-slate-400">
              {document.content}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
