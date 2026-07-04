import { useState, type ReactNode } from 'react';
import { Check, Copy, Download, ScrollText } from 'lucide-react';
import type { InvestigationResult } from '../types/investigation';
import { buildMemoMarkdown, memoFilename } from '../lib/memo';

interface ExecutiveMemoProps {
  result: InvestigationResult;
}

export default function ExecutiveMemo({ result }: ExecutiveMemoProps) {
  const [copied, setCopied] = useState(false);
  const { decision } = result;
  const markdown = buildMemoMarkdown(result);
  const filename = memoFilename(result);
  const confidencePct = Math.round(decision.confidence <= 1 ? decision.confidence * 100 : decision.confidence);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(markdown);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard API unavailable (e.g. insecure context) — nothing else to do.
    }
  };

  const handleDownload = () => {
    const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <section className="rounded-lg border border-slate-800 bg-slate-900/40">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 px-5 py-3.5">
        <div className="flex items-center gap-2">
          <ScrollText size={15} className="text-amber-400" />
          <h2 className="text-sm font-semibold text-slate-200">Executive Memo</h2>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 px-2.5 py-1.5 text-[11px] font-medium text-slate-300 transition-colors hover:border-slate-600 hover:bg-slate-800/60"
          >
            {copied ? <Check size={12} className="text-emerald-400" /> : <Copy size={12} />}
            {copied ? 'Copied' : 'Copy Markdown'}
          </button>
          <button
            type="button"
            onClick={handleDownload}
            className="inline-flex items-center gap-1.5 rounded-md border border-amber-500/30 bg-amber-500/10 px-2.5 py-1.5 text-[11px] font-medium text-amber-300 transition-colors hover:bg-amber-500/15"
          >
            <Download size={12} />
            {filename}
          </button>
        </div>
      </div>

      <div className="space-y-5 p-5">
        <MemoSection title="Executive Summary">
          <p className="text-[13px] leading-relaxed text-slate-300">{decision.outcome}</p>
        </MemoSection>

        <MemoSection title="Decision">
          <p className="text-[13px] leading-relaxed text-slate-300">
            <span className="font-semibold text-slate-100">{decision.decision}</span>
            <span className="text-slate-600"> &middot; </span>
            {confidencePct}% confidence
          </p>
          {decision.confidence_explanation && (
            <p className="mt-1 text-[12.5px] leading-relaxed text-slate-500">{decision.confidence_explanation}</p>
          )}
        </MemoSection>

        <MemoSection title="Why">
          <BulletList items={decision.reasoning} fallback="No specific reasoning was recorded." />
        </MemoSection>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <MemoSection title="Evidence Used" tone="positive">
            <BulletList
              items={decision.evidence_found}
              fallback="No supporting evidence was identified."
              tone="positive"
            />
          </MemoSection>
          <MemoSection title="Missing Information" tone="warning">
            <BulletList
              items={decision.evidence_missing}
              fallback="No missing evidence was identified."
              tone="warning"
            />
          </MemoSection>
        </div>

        <MemoSection title="Business Risks" tone="warning">
          <BulletList
            items={decision.risks}
            fallback="No material risks beyond the gaps above were identified."
            tone="warning"
          />
        </MemoSection>

        <MemoSection title="Recommended Actions">
          {decision.recommendation && (
            <p className="mb-2.5 text-[13px] leading-relaxed text-slate-300">{decision.recommendation}</p>
          )}
          <BulletList items={decision.recommended_actions} fallback="No further action recommended." />
        </MemoSection>

        <MemoSection title="Sources">
          {decision.citations.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {decision.citations.map((citation) => (
                <span
                  key={citation}
                  className="rounded border border-amber-500/30 bg-amber-500/10 px-2 py-1 font-mono text-[11px] text-amber-300"
                >
                  {citation}
                </span>
              ))}
            </div>
          ) : (
            <p className="text-[12.5px] text-slate-500">No documents were cited in support of this decision.</p>
          )}
        </MemoSection>
      </div>
    </section>
  );
}

function MemoSection({
  title,
  tone,
  children,
}: {
  title: string;
  tone?: 'positive' | 'warning';
  children: ReactNode;
}) {
  const toneClass =
    tone === 'positive' ? 'text-emerald-500/80' : tone === 'warning' ? 'text-amber-500/80' : 'text-slate-500';
  return (
    <div>
      <p className={`text-[11px] font-semibold uppercase tracking-wide ${toneClass}`}>{title}</p>
      <div className="mt-2">{children}</div>
    </div>
  );
}

function BulletList({
  items,
  fallback,
  tone,
}: {
  items: string[];
  fallback: string;
  tone?: 'positive' | 'warning';
}) {
  if (items.length === 0) {
    return <p className="text-[12.5px] leading-relaxed text-slate-500">{fallback}</p>;
  }
  const dotClass = tone === 'positive' ? 'bg-emerald-500/70' : tone === 'warning' ? 'bg-amber-500/70' : 'bg-slate-600';
  return (
    <ul className="space-y-1.5">
      {items.map((item, index) => (
        <li key={index} className="flex gap-2 text-[12.5px] leading-relaxed text-slate-300">
          <span className={`mt-1.5 h-1 w-1 shrink-0 rounded-full ${dotClass}`} />
          {item}
        </li>
      ))}
    </ul>
  );
}
