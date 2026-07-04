import { useState, type FormEvent } from 'react';
import { FileText, Loader2, Search } from 'lucide-react';

const EXAMPLE_PROPOSALS = [
  'Deprecate the Legacy Invoicing API',
  'Migrate enterprise customers to the new billing engine',
  'Sunset the on-prem SSO connector',
];

interface ProposalInputProps {
  onSubmit: (proposal: string) => void;
  isLoading: boolean;
  error?: string | null;
}

export default function ProposalInput({ onSubmit, isLoading, error }: ProposalInputProps) {
  const [proposal, setProposal] = useState('');

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = proposal.trim();
    if (!trimmed || isLoading) return;
    onSubmit(trimmed);
  };

  return (
    <section className="rounded-lg border border-slate-800 bg-slate-900/40">
      <div className="flex items-center gap-2 border-b border-slate-800 px-5 py-3.5">
        <FileText size={15} className="text-amber-400" />
        <h2 className="text-sm font-semibold text-slate-200">Proposal Intake</h2>
      </div>

      <form onSubmit={handleSubmit} className="p-5">
        <label htmlFor="proposal" className="mb-2 block text-xs font-medium text-slate-500">
          Describe the decision that needs to be validated
        </label>
        <textarea
          id="proposal"
          value={proposal}
          onChange={(event) => setProposal(event.target.value)}
          disabled={isLoading}
          rows={3}
          placeholder="e.g. Deprecate the Legacy Invoicing API"
          className="w-full resize-none rounded-md border border-slate-700 bg-slate-950/60 px-3.5 py-3 text-sm text-slate-100 placeholder:text-slate-600 outline-none transition-colors focus:border-amber-500/60 focus:ring-1 focus:ring-amber-500/40 disabled:opacity-60"
        />

        <div className="mt-3 flex flex-wrap gap-1.5">
          {EXAMPLE_PROPOSALS.map((example) => (
            <button
              key={example}
              type="button"
              disabled={isLoading}
              onClick={() => setProposal(example)}
              className="rounded-full border border-slate-800 bg-slate-900 px-2.5 py-1 text-[11px] text-slate-400 transition-colors hover:border-slate-600 hover:text-slate-200 disabled:opacity-50"
            >
              {example}
            </button>
          ))}
        </div>

        {error && (
          <p className="mt-3 rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-300">
            {error}
          </p>
        )}

        <div className="mt-4 flex justify-end">
          <button
            type="submit"
            disabled={isLoading || !proposal.trim()}
            className="inline-flex items-center gap-2 rounded-md bg-amber-500 px-4 py-2 text-sm font-semibold text-slate-950 transition-colors hover:bg-amber-400 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400"
          >
            {isLoading ? (
              <>
                <Loader2 size={15} className="animate-spin" />
                Investigating&hellip;
              </>
            ) : (
              <>
                <Search size={15} />
                Run Investigation
              </>
            )}
          </button>
        </div>
      </form>
    </section>
  );
}
