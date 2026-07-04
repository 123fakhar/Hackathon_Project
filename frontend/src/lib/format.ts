import type { Decision } from '../types/investigation';

const CATEGORY_LABELS: Record<string, string> = {
  architecture_decisions: 'Architecture Decision',
  customer_feedback: 'Customer Feedback',
  incidents: 'Incident',
  jira_history: 'Jira History',
  meetings: 'Meeting Notes',
  policies: 'Policy',
  slack: 'Slack',
};

export function formatCategory(category: string | null | undefined): string {
  if (!category) return 'General';
  return (
    CATEGORY_LABELS[category] ??
    category
      .split('_')
      .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ')
  );
}

export function formatConfidence(confidence: number): string {
  const pct = confidence <= 1 ? confidence * 100 : confidence;
  return `${Math.round(pct)}%`;
}

interface DecisionStyle {
  label: string;
  textClass: string;
  bgClass: string;
  borderClass: string;
  dotClass: string;
}

const DECISION_STYLES: Record<Decision, DecisionStyle> = {
  Approve: {
    label: 'Approve',
    textClass: 'text-emerald-400',
    bgClass: 'bg-emerald-500/10',
    borderClass: 'border-emerald-500/30',
    dotClass: 'bg-emerald-400',
  },
  Reject: {
    label: 'Reject',
    textClass: 'text-red-400',
    bgClass: 'bg-red-500/10',
    borderClass: 'border-red-500/30',
    dotClass: 'bg-red-400',
  },
  'Needs More Information': {
    label: 'Needs More Information',
    textClass: 'text-amber-400',
    bgClass: 'bg-amber-500/10',
    borderClass: 'border-amber-500/30',
    dotClass: 'bg-amber-400',
  },
};

export function decisionStyle(decision: Decision): DecisionStyle {
  return (
    DECISION_STYLES[decision] ?? {
      label: decision,
      textClass: 'text-slate-300',
      bgClass: 'bg-slate-500/10',
      borderClass: 'border-slate-500/30',
      dotClass: 'bg-slate-400',
    }
  );
}
