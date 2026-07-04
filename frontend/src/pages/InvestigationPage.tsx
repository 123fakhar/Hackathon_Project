import { useMemo, useRef, useState } from 'react';

import { Loader2 } from 'lucide-react';

import Header from '../components/Header';

import ProposalInput from '../components/ProposalInput';

import InvestigatingStatus from '../components/InvestigatingStatus';

import InvestigationPlan from '../components/InvestigationPlan';

import InvestigationSummary from '../components/InvestigationSummary';

import LiveInvestigationFeed, { type FeedStepData } from '../components/LiveInvestigationFeed';

import DecisionCard from '../components/DecisionCard';

import ActionsTaken from '../components/ActionsTaken';

import SourcesPanel from '../components/SourcesPanel';

import ExecutiveMemo from '../components/ExecutiveMemo';

import EvidenceGraph from '../components/graph/EvidenceGraph';

import { streamInvestigation, InvestigationApiError } from '../lib/api';

import type { InvestigationGraph } from '../types/graph';

import type {

  DecisionReadyData,

  DecisionResult,

  EnterpriseDocument,

  EvaluatorUpdateData,

  EvidenceFoundData,

  GraphUpdateData,

  InvestigationEvent,

  InvestigationEventName,

  InvestigationPlan as InvestigationPlanType,

  InvestigationResult,

  PlanCreatedData,

  RetrievalStartedData,

  TicketCreatedData,

  TicketResult,

} from '../types/investigation';



type ViewState = 'idle' | 'loading' | 'error' | 'done';

type WorkspaceTab = 'investigation' | 'graph';



interface LiveState {

  proposal: string;

  plan: InvestigationPlanType | null;

  steps: FeedStepData[];

  decision: DecisionResult | null;

  ticket: TicketResult | null;

  graph: InvestigationGraph | null;

  lastEvent: InvestigationEventName | null;

  stepInProgress: number | null;

}



const EMPTY_LIVE_STATE: LiveState = {

  proposal: '',

  plan: null,

  steps: [],

  decision: null,

  ticket: null,

  graph: null,

  lastEvent: null,

  stepInProgress: null,

};



/** Folds one SSE event into the accumulated live view — the sole place that interprets event shapes. */

function applyEvent(prev: LiveState, event: InvestigationEvent): LiveState {

  if (event.event === 'error') {

    return { ...prev, lastEvent: 'error' };

  }



  const next: LiveState = { ...prev, lastEvent: event.event, stepInProgress: event.step ?? prev.stepInProgress };



  switch (event.event) {

    case 'plan_created': {

      next.plan = (event.data as unknown as PlanCreatedData).plan;

      return next;

    }



    case 'graph_update': {

      next.graph = (event.data as unknown as GraphUpdateData).graph;

      return next;

    }



    case 'retrieval_started': {

      const data = event.data as unknown as RetrievalStartedData;

      const step: FeedStepData = {

        step_number: event.step ?? prev.steps.length + 1,

        query: data.query,

        category: data.category,

        documents_found: [],

      };

      next.steps = [...prev.steps, step];

      return next;

    }



    case 'evidence_found': {

      const data = event.data as unknown as EvidenceFoundData;

      next.steps = prev.steps.map((step) =>

        step.step_number === event.step ? { ...step, documents_found: data.documents_found } : step,

      );

      return next;

    }



    case 'evaluator_update': {

      const data = event.data as unknown as EvaluatorUpdateData;

      next.steps = prev.steps.map((step) =>

        step.step_number === event.step

          ? {

              ...step,

              observation: data.observation,

              reasoning: data.reasoning,

              hypothesis: data.hypothesis,

              next_investigation: data.next_investigation,

              evidence_summary: data.evidence_summary,

              missing_evidence: data.missing_evidence,

              continued: data.continue,

            }

          : step,

      );

      return next;

    }



    case 'decision_ready': {

      next.decision = (event.data as unknown as DecisionReadyData).decision;

      return next;

    }



    case 'ticket_created': {

      next.ticket = (event.data as unknown as TicketCreatedData).ticket;

      return next;

    }

    case 'completed': {
      const completed = (event.data as { result: InvestigationResult }).result;
      if (completed.graph?.nodes?.length) {
        next.graph = completed.graph;
      }
      return next;
    }

    default:

      return next;

  }

}



export default function InvestigationPage() {

  const [viewState, setViewState] = useState<ViewState>('idle');

  const [activeTab, setActiveTab] = useState<WorkspaceTab>('investigation');

  const [live, setLive] = useState<LiveState>(EMPTY_LIVE_STATE);

  const [result, setResult] = useState<InvestigationResult | null>(null);

  const [error, setError] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);



  const handleSubmit = async (proposal: string) => {

    abortRef.current?.abort();

    const controller = new AbortController();

    abortRef.current = controller;



    setViewState('loading');

    setError(null);

    setResult(null);

    setActiveTab('investigation');

    setLive({ ...EMPTY_LIVE_STATE, proposal });



    try {

      await streamInvestigation(

        proposal,

        (event) => {

          setLive((prev) => applyEvent(prev, event));

          if (event.event === 'completed') {

            setResult((event.data as { result: InvestigationResult }).result);

          }

        },

        controller.signal,

      );

      setViewState('done');

    } catch (err) {

      if (controller.signal.aborted) return;

      const message =

        err instanceof InvestigationApiError

          ? err.message

          : 'Something went wrong while running the investigation.';

      setError(message);

      setViewState('error');

    }

  };



  const handleReset = () => {

    abortRef.current?.abort();

    setViewState('idle');

    setResult(null);

    setError(null);

    setActiveTab('investigation');

    setLive(EMPTY_LIVE_STATE);

  };



  const isLoading = viewState === 'loading';

  const isDone = viewState === 'done' && result !== null;

  const showWorkspace = isLoading || isDone;



  const activeProposal = result?.proposal ?? live.proposal;

  const activePlan = result?.plan ?? live.plan;

  const activeSteps: FeedStepData[] = result?.steps ?? live.steps;

  const activeDecision = result?.decision ?? live.decision;

  const activeTicket = result?.ticket ?? live.ticket;

  const activeGraph = result?.graph ?? live.graph;



  const investigatedCategories = useMemo(() => {

    const categories = new Set<string>();

    activeSteps.forEach((step) => {

      if (step.category) categories.add(step.category);

    });

    return categories;

  }, [activeSteps]);



  const allSources = useMemo(() => {

    const seen = new Map<string, EnterpriseDocument>();

    activeSteps.forEach((step) => {

      step.documents_found.forEach((doc) => {

        if (!seen.has(doc.id)) seen.set(doc.id, doc);

      });

    });

    return Array.from(seen.values());

  }, [activeSteps]);



  return (

    <div className="flex min-h-screen flex-col bg-[#0a0c10]">

      <Header onNewInvestigation={viewState !== 'idle' ? handleReset : undefined} />



      <main className="mx-auto w-full max-w-7xl flex-1 px-6 py-8">

        {!showWorkspace && (

          <div className="mx-auto max-w-2xl">

            <ProposalInput onSubmit={handleSubmit} isLoading={false} error={viewState === 'error' ? error : null} />

          </div>

        )}



        {showWorkspace && (

          <div className="space-y-6">

            <section className="rounded-lg border border-slate-800 bg-slate-900/40 px-5 py-4">

              <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">

                Proposal Under Review

              </p>

              <p className="mt-1.5 text-[15px] font-medium text-slate-100">{activeProposal}</p>

            </section>



            <div className="flex gap-2 border-b border-slate-800 pb-1">

              <button

                type="button"

                onClick={() => setActiveTab('investigation')}

                className={`rounded-t-md px-4 py-2 text-sm font-medium transition-colors ${

                  activeTab === 'investigation'

                    ? 'border-b-2 border-amber-400 text-amber-300'

                    : 'text-slate-500 hover:text-slate-300'

                }`}

              >

                Investigation

              </button>

              <button

                type="button"

                onClick={() => setActiveTab('graph')}

                className={`rounded-t-md px-4 py-2 text-sm font-medium transition-colors ${

                  activeTab === 'graph'

                    ? 'border-b-2 border-amber-400 text-amber-300'

                    : 'text-slate-500 hover:text-slate-300'

                }`}

              >

                Evidence Graph

                {activeGraph && (

                  <span className="ml-2 font-mono text-[11px] text-slate-500">{activeGraph.nodes.length}</span>

                )}

              </button>

            </div>



            {activeTab === 'graph' ? (

              <EvidenceGraph graph={activeGraph} steps={activeSteps} isLive={isLoading} />

            ) : (

              <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">

                <div className="min-w-0 space-y-6">

                  {isLoading && <InvestigatingStatus lastEvent={live.lastEvent} step={live.stepInProgress} />}



                  {isDone && result && (

                    <InvestigationSummary summary={result.summary} outcome={result.decision.outcome} />

                  )}



                  <LiveInvestigationFeed

                    steps={activeSteps}

                    trailing={

                      isLoading &&

                      (live.lastEvent === 'retrieval_started' ||

                        live.lastEvent === 'evidence_found' ||

                        live.lastEvent === 'evaluator_update' ||

                        live.lastEvent === 'graph_update') ? (

                        <div className="flex items-center gap-2 text-xs text-slate-500">

                          <Loader2 size={13} className="animate-spin text-amber-400" />

                          {live.lastEvent === 'evaluator_update'

                            ? 'Evaluating retrieved evidence\u2026'

                            : live.lastEvent === 'graph_update'

                              ? 'Updating reasoning graph\u2026'

                              : 'Retrieving documents\u2026'}

                        </div>

                      ) : undefined

                    }

                  />



                  {activeDecision && <DecisionCard decision={activeDecision} />}



                  {activeTicket && (

                    <ActionsTaken

                      ticket={activeTicket}

                      recommendedActions={activeDecision?.recommended_actions ?? []}

                    />

                  )}



                  {isDone && result && <ExecutiveMemo result={result} />}

                </div>



                <div className="space-y-6">

                  {activePlan && (

                    <InvestigationPlan plan={activePlan} investigatedCategories={investigatedCategories} />

                  )}

                  <SourcesPanel documents={allSources} citedIds={activeDecision?.citations ?? []} />

                </div>

              </div>

            )}

          </div>

        )}

      </main>

    </div>

  );

}


