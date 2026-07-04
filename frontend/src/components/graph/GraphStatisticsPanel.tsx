import type { GraphStatistics } from '../../types/graph';
import { formatConfidence } from '../../lib/format';

interface GraphStatisticsPanelProps {
  statistics: GraphStatistics;
}

const STAT_ITEMS: Array<{ key: keyof GraphStatistics; label: string; format?: 'percent' }> = [
  { key: 'total_searches', label: 'Total searches' },
  { key: 'retrieval_rounds', label: 'Retrieval rounds' },
  { key: 'evidence_nodes', label: 'Evidence documents' },
  { key: 'unique_findings', label: 'Unique findings' },
  { key: 'missing_evidence', label: 'Missing evidence' },
  { key: 'policies', label: 'Policies' },
  { key: 'architecture_docs', label: 'Architecture docs' },
  { key: 'meeting_notes', label: 'Meeting notes' },
  { key: 'customer_docs', label: 'Customer feedback' },
  { key: 'incident_docs', label: 'Incidents' },
  { key: 'slack_discussions', label: 'Slack discussions' },
  { key: 'jira_items', label: 'Jira items' },
  { key: 'contradictions', label: 'Contradictions' },
  { key: 'average_evidence_strength', label: 'Average evidence strength', format: 'percent' },
  { key: 'average_edge_confidence', label: 'Average edge confidence', format: 'percent' },
];

function displayValue(statistics: GraphStatistics, key: keyof GraphStatistics, format?: 'percent') {
  const value = statistics[key];
  if (value == null) return '—';
  if (format === 'percent') return formatConfidence(Number(value));
  return String(value);
}

export default function GraphStatisticsPanel({ statistics }: GraphStatisticsPanelProps) {
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-4">
      <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
        Investigation statistics
      </p>
      <dl className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-4">
        {STAT_ITEMS.map(({ key, label, format }) => (
          <div key={key} className="rounded-md border border-slate-800/80 bg-black/20 px-3 py-2">
            <dt className="text-[10px] uppercase tracking-wide text-slate-500">{label}</dt>
            <dd className="mt-0.5 font-mono text-lg text-slate-200">
              {displayValue(statistics, key, format)}
            </dd>
          </div>
        ))}
        <div className="col-span-2 rounded-md border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 md:col-span-3 xl:col-span-4">
          <dt className="text-[10px] uppercase tracking-wide text-emerald-400/80">Decision confidence</dt>
          <dd className="mt-0.5 font-mono text-lg text-emerald-300">
            {formatConfidence(statistics.decision_confidence)}
          </dd>
        </div>
      </dl>
    </div>
  );
}
