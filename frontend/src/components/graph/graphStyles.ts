import type { GraphNodeType } from '../../types/graph';

export const NODE_TYPE_COLORS: Record<
  GraphNodeType,
  { bg: string; border: string; text: string; chip: string }
> = {
  proposal: {
    bg: 'bg-blue-600/20',
    border: 'border-blue-500/60',
    text: 'text-blue-100',
    chip: 'bg-blue-500/30 text-blue-200',
  },
  question: {
    bg: 'bg-violet-600/20',
    border: 'border-violet-500/60',
    text: 'text-violet-100',
    chip: 'bg-violet-500/30 text-violet-200',
  },
  search: {
    bg: 'bg-sky-600/20',
    border: 'border-sky-400/60',
    text: 'text-sky-100',
    chip: 'bg-sky-500/30 text-sky-200',
  },
  evidence: {
    bg: 'bg-white/95',
    border: 'border-slate-300/80',
    text: 'text-slate-900',
    chip: 'bg-slate-200 text-slate-700',
  },
  finding: {
    bg: 'bg-emerald-600/20',
    border: 'border-emerald-500/60',
    text: 'text-emerald-100',
    chip: 'bg-emerald-500/30 text-emerald-200',
  },
  gap: {
    bg: 'bg-orange-600/20',
    border: 'border-orange-500/60',
    text: 'text-orange-100',
    chip: 'bg-orange-500/30 text-orange-200',
  },
  policy: {
    bg: 'bg-indigo-600/25',
    border: 'border-indigo-400/60',
    text: 'text-indigo-100',
    chip: 'bg-indigo-500/30 text-indigo-200',
  },
  architecture: {
    bg: 'bg-cyan-600/20',
    border: 'border-cyan-500/60',
    text: 'text-cyan-100',
    chip: 'bg-cyan-500/30 text-cyan-200',
  },
  incident: {
    bg: 'bg-red-600/20',
    border: 'border-red-500/60',
    text: 'text-red-100',
    chip: 'bg-red-500/30 text-red-200',
  },
  customer: {
    bg: 'bg-pink-600/20',
    border: 'border-pink-500/60',
    text: 'text-pink-100',
    chip: 'bg-pink-500/30 text-pink-200',
  },
  decision: {
    bg: 'bg-blue-950/70',
    border: 'border-blue-400/70',
    text: 'text-blue-50',
    chip: 'bg-blue-800/60 text-blue-100',
  },
  recommendation: {
    bg: 'bg-teal-600/25',
    border: 'border-teal-400/70',
    text: 'text-teal-50',
    chip: 'bg-teal-500/30 text-teal-100',
  },
};

export function formatNodeType(type: GraphNodeType): string {
  return type.replace(/_/g, ' ');
}
