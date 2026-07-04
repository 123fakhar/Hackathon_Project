import { useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  ClipboardList,
  FileSearch,
  ScanSearch,
  Gavel,
  Ticket,
} from 'lucide-react';
import Header from '../components/Header';

const WORKFLOW_STEPS = [
  {
    icon: ClipboardList,
    title: 'Plan',
    description: 'Reads the proposal and drafts an investigation plan of what must be checked before a decision is safe.',
  },
  {
    icon: FileSearch,
    title: 'Retrieve',
    description: 'Searches architecture decisions, incidents, policies, Slack, Jira, meetings, and customer feedback.',
  },
  {
    icon: ScanSearch,
    title: 'Evaluate',
    description: 'Weighs each batch of evidence and decides whether the case is settled or needs another query.',
  },
  {
    icon: Gavel,
    title: 'Decide',
    description: 'Renders a grounded recommendation with a deterministic confidence score and cited sources.',
  },
  {
    icon: Ticket,
    title: 'Act',
    description: 'Files a real follow-up ticket so the recommendation turns into an auditable next step.',
  },
];

export default function LandingPage() {
  const navigate = useNavigate();

  return (
    <div className="flex min-h-screen flex-col bg-[#0a0c10]">
      <Header />

      <main className="flex-1">
        <section className="mx-auto max-w-5xl px-6 pt-20 pb-16 text-center">
          <div className="mx-auto mb-6 inline-flex items-center gap-2 rounded-full border border-slate-700/80 bg-slate-900/60 px-3.5 py-1.5 text-[11px] font-medium uppercase tracking-[0.12em] text-slate-400">
            <span className="h-1.5 w-1.5 rounded-full bg-amber-400" />
            Enterprise Decision Validation Agent
          </div>

          <h1 className="text-4xl font-semibold tracking-tight text-slate-50 sm:text-5xl">
            Don&rsquo;t decide blind.
            <br />
            <span className="text-amber-400">Investigate before you commit.</span>
          </h1>

          <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-slate-400 sm:text-lg">
            DecisionForge takes a proposed change, plans what needs to be verified, and works through your
            company&rsquo;s own architecture decisions, incidents, policies, and communications until the
            evidence runs out &mdash; then it delivers a cited recommendation and opens the ticket to act on it.
          </p>

          <div className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <button
              type="button"
              onClick={() => navigate('/investigate')}
              className="group inline-flex items-center gap-2 rounded-md bg-amber-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition-colors hover:bg-amber-400"
            >
              Begin an Investigation
              <ArrowRight size={16} className="transition-transform group-hover:translate-x-0.5" />
            </button>
          </div>

          <p className="mx-auto mt-5 max-w-xl text-xs text-slate-600">
            Not a chatbot. Not a lookup box over your documents. Every run is a fresh, evidence-driven
            investigation grounded in your enterprise record.
          </p>
        </section>

        <section className="border-t border-slate-800/70 bg-[#0b0e13]">
          <div className="mx-auto max-w-6xl px-6 py-14">
            <h2 className="text-center text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">
              The Investigation Loop
            </h2>

            <div className="relative mt-10 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-5">
              {WORKFLOW_STEPS.map((step, index) => {
                const Icon = step.icon;
                return (
                  <div key={step.title} className="relative flex flex-col items-start">
                    <div className="mb-4 flex items-center gap-3">
                      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-slate-700 bg-slate-900 text-amber-400">
                        <Icon size={16} strokeWidth={2} />
                      </span>
                      <span className="font-mono text-[11px] text-slate-600">
                        {String(index + 1).padStart(2, '0')}
                      </span>
                    </div>
                    <h3 className="text-sm font-semibold text-slate-100">{step.title}</h3>
                    <p className="mt-1.5 text-[13px] leading-relaxed text-slate-500">{step.description}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-5xl px-6 py-14">
          <div className="grid grid-cols-1 gap-px overflow-hidden rounded-lg border border-slate-800 bg-slate-800 sm:grid-cols-3">
            <div className="bg-[#0a0c10] p-6">
              <p className="text-2xl font-semibold text-slate-100">7</p>
              <p className="mt-1 text-xs text-slate-500">Enterprise document categories searched per case</p>
            </div>
            <div className="bg-[#0a0c10] p-6">
              <p className="text-2xl font-semibold text-slate-100">Dynamic</p>
              <p className="mt-1 text-xs text-slate-500">Follow-up queries issued only when evidence demands it</p>
            </div>
            <div className="bg-[#0a0c10] p-6">
              <p className="text-2xl font-semibold text-slate-100">Cited</p>
              <p className="mt-1 text-xs text-slate-500">Every recommendation traces back to source documents</p>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-800/70 px-6 py-6">
        <p className="mx-auto max-w-6xl text-center text-[11px] text-slate-600">
          Reasoning engine powered by Vultr Serverless Inference &middot; DecisionForge
        </p>
      </footer>
    </div>
  );
}
