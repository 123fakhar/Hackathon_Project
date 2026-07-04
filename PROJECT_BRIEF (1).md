# DecisionForge — Complete Build Specification (v3)

**Purpose of this document:** hand this entire file to Codex (or any coding agent) as the single
source of truth to build this project almost completely end-to-end. Every architectural
decision, schema, and setup step below has been checked against the hackathon brief and, where
it concerns Vultr, against Vultr's live documentation. Sections marked ⚠️ need a human to verify
one live detail before build — flagged explicitly rather than guessed.

**What's new in v3:** an investigation graph view has been added to the frontend (Section 4.1) —
a visual DAG of documents and references that lights up live as the agent investigates, and
shows which sources ended up supporting the final decision. One field (`triggered_by`) was added
to the evaluator's output schema (Section 5.2) to make the graph's edges exact rather than
approximated. Everything else is carried over from v2 unchanged.

---

## 1. What this project is and why it satisfies the brief

**One-line pitch:** DecisionForge is an enterprise agent that investigates a proposed business
decision — plans what to check, searches company history, follows evidence wherever it leads,
and produces a grounded recommendation plus a real follow-up action — instead of answering a
question once and stopping.

**Brief requirement → how this satisfies it:**

| Brief requirement | How DecisionForge satisfies it |
|---|---|
| Plans | A planner stage runs first and outputs a visible investigation plan before any search happens |
| Retrieves more than once when needed | An evaluator stage decides after each search whether to search again, and *what* to search next, based on what it just found |
| Calls tools | Creates a real ticket artifact file; simulates Slack/owner notification |
| Makes decisions | Approve / Reject / Needs More Information, with a deterministic (not hallucinated) confidence score and citations |
| Produces an outcome a real team could use | A ticket artifact **and** a short plain-English memo — not just raw JSON |
| Not a "single retrieve-then-answer call" / not basic RAG | The next search is chosen by the model based on evidence found, not a fixed sequence — this is the single most important property to get right, and now it's also *visually* demonstrated via the live investigation graph (Section 4.1), not just narrated in text |

**Industry-vertical note:** the brief lists Telecommunications, Healthcare, Finance, and
Hospitality as example industries ("industries **like**..." — illustrative, not exhaustive).
This project is built as a horizontal decision-investigation engine, demoed on an internal
enterprise-IT scenario. State this explicitly in the pitch opening (see Section 8) so it reads
as a deliberate choice, not an oversight.

### 1.1 Do not build around VultronRetriever

The hackathon resource list mentions VultronRetriever models on Hugging Face for "core
reasoning." These are visual document retrievers (ColBERT/ColPali-style late-interaction models)
that score *rendered page images*, not text — the model card itself states they're out of scope
for generative QA. Your dataset is structured JSON text, not scanned pages, and serving these
models requires GPU inference, which isn't available for this event. Do not attempt to use them.
Retrieval in this project stays local keyword search + reference-following (Section 4, 4.1); all
reasoning routes through Vultr Serverless Inference's standard chat-completions endpoint
(Section 3). If asked by a judge, the honest answer is: evaluated, found it's the wrong modality
for this dataset, used the standard chat models instead.

---

## 2. Compliance checklist — re-check this before submitting

- [ ] Not a basic RAG app: retrieval path visibly branches based on evidence, not fixed order — and the graph view makes this visible, not just the text feed
- [ ] Not primarily a dashboard: UI is a live investigation feed + graph, not a static report browser
- [ ] All LLM calls route through Vultr Serverless Inference, not another provider
- [ ] Repository is public
- [ ] Demo only shows work built during the hackathon window
- [ ] No banned category applies (not a mental health advisor, basic RAG, Streamlit app, image analyzer, etc.)
- [ ] Have a one-line, confident answer ready for "why not VultronRetriever?" (see 1.1)
- [ ] Hackathon credits claimed and confirmed working before you start building (see 3.0)
- [ ] Both dataset chains confirmed acyclic (see DATASET_SPEC.md Section 2) before wiring the graph view

---

## 3.0 Claim your hackathon credits first (do this before anything else)

$200 in Vultr credit is available per developer, but it isn't automatic — follow the "How to
Claim Hackathon Credits" account setup guide linked on the hackathon resource page and confirm
credit shows in your Vultr account **before** provisioning the inference subscription below.

---

## 3. Vultr Serverless Inference — verified setup

**Note on documentation paths:** Serverless Inference docs live at
`docs.vultr.com/products/compute/serverless-inference`. General API reference is at
`vultr.com/api`.

### 3.1 Provisioning a subscription

**Via Console (recommended for speed):**
1. Log into the Vultr Console.
2. Navigate to **Products → Compute → Serverless Inference**.
3. Click **Add Serverless Inference**.
4. Give it a label (e.g. `decisionforge`), acknowledge the supported-models and charges note, click **Add Serverless Inference**.

**Via API:**
```bash
curl "https://api.vultr.com/v2/inference" \
    -X POST \
    -H "Authorization: Bearer ${VULTR_ACCOUNT_API_KEY}" \
    -H "Content-Type: application/json" \
    --data '{"label": "decisionforge"}'
```

**Via CLI:**
```bash
vultr-cli inference create --label decisionforge
```

`VULTR_ACCOUNT_API_KEY` above is your general Vultr account API key, used only for *managing*
the subscription — it is **not** the key you use to call the model.

### 3.2 Getting the inference-specific API key

**Via Console:** Products → Compute → Serverless Inference → click your subscription → copy the
**API Key** shown on its overview page.

**Via API:**
```bash
curl "https://api.vultr.com/v2/inference" -X GET -H "Authorization: Bearer ${VULTR_ACCOUNT_API_KEY}"
curl "https://api.vultr.com/v2/inference/{inference-id}" -X GET -H "Authorization: Bearer ${VULTR_ACCOUNT_API_KEY}"
```

This inference-specific key is what goes into `VULTR_API_KEY` in the code in this repo.

### 3.3 Calling the model

Base URL: `https://api.vultrinference.com/v1`
Chat completions endpoint: `https://api.vultrinference.com/v1/chat/completions`
OpenAI-compatible — the standard OpenAI SDK works with `base_url` set to the above.

```python
import openai
client = openai.OpenAI(
    api_key=VULTR_API_KEY,
    base_url="https://api.vultrinference.com/v1",
)
response = client.chat.completions.create(
    model="<model-name>",
    messages=[{"role": "user", "content": "..."}],
)
```

Plain REST equivalent:
```bash
curl "https://api.vultrinference.com/v1/chat/completions" \
    -X POST \
    -H "Authorization: Bearer ${VULTR_API_KEY}" \
    -H "Content-Type: application/json" \
    --data '{"model": "<model-name>", "messages": [{"role":"user","content":"test"}]}'
```

**⚠️ Model listing endpoint — check both:**
```bash
curl "https://api.vultrinference.com/v1/chat/models" -H "Authorization: Bearer ${VULTR_API_KEY}"
curl "https://api.vultrinference.com/v1/models" -H "Authorization: Bearer ${VULTR_API_KEY}"
```
Run both at the start and use whichever responds with your account's model list.

### 3.4 Which model to choose

Confirmed available chat models as of last check: `qwen2.5-32b-instruct`,
`qwen2.5-coder-32b-instruct`, `llama-3.1-70b-instruct-fp8`, `llama-3.3-70b-instruct-fp8`,
`deepseek-r1-distill-qwen-32b`, `deepseek-r1-distill-llama-70b`, `hermes-3-llama-3.1-70b-fp8`,
`mistral-nemo-instruct-240`, `qwq-32b-awq`, `kimi-k2-instruct`.
**⚠️ Verify against your own account's `/v1/chat/models` or `/v1/models` response.**

**Recommendation:** use **`qwen2.5-32b-instruct`** (or `llama-3.3-70b-instruct-fp8` if latency
allows) for all three reasoning stages (planner, evaluator, decision) — reliable instruction
following and clean JSON output matter more here than raw reasoning power. Avoid
`deepseek-r1-*`/`qwq-32b-awq` — they emit chain-of-thought text that's harder to force into
clean JSON and adds latency during a live streamed demo. Do not use VultronRetriever (Section 1.1).

```bash
export VULTR_MODEL="qwen2.5-32b-instruct"
```

### 3.5 Cost awareness

Billed per input/output token. $200 credit is more than sufficient for a hackathon's testing and
demo runs with a 32B model — avoid unattended retry loops or automated load tests.

### 3.6 Retrieval stays local, not Vultr-hosted

Retrieval is plain Python keyword search + reference-following over local JSON files (Section
6). Vultr Serverless Inference is used *only* for the three reasoning calls. This keeps the
"not basic RAG" story clean — retrieval is a tool the agent calls repeatedly and conditionally,
not a single vector lookup wrapped around a chat call.

---

## 4. Architecture

```
React frontend
  ├── EventSource / SSE client
  ├── PlanView            — renders the investigation plan as it streams in
  ├── StepFeed            — narrative Why/Found/Next per step (existing v2 view)
  ├── InvestigationGraph  — NEW: live DAG of documents + references (Section 4.1)
  ├── DecisionCard        — decision, confidence, reasoning, citations
  └── ActionResult        — ticket + memo confirmation
        │
        ▼
FastAPI backend (single /investigate endpoint, streams SSE)
        │
        ▼
Agent loop (Python, plain loop — no framework needed at this scale)
        │
        ├── plan()              → one Vultr call → investigation plan JSON
        ├── run_investigation() → loop of Vultr calls, each one:
        │                          - searches one document category
        │                          - evaluates findings, decides next search or stop
        ├── decide()            → one Vultr call → final decision JSON
        └── act()               → writes ticket_<id>.json + memo_<id>.md to disk
        │
        ▼
Document store (JSON files on disk, keyword search + reference-following — no vector DB needed)
```

Do not add LangGraph, a vector database, an agent framework, or a physics/force-directed graph
library. A plain Python loop, keyword search, and a deterministic graph layout (Section 4.1) are
more reliable to build, debug, and demo live than anything more elaborate at this scope.

### 4.1 Investigation graph — new UX feature

**Why:** the step feed already tells the "not fixed sequence" story in words. The graph makes it
visible in one glance — a judge sees documents light up and branch live, which is a stronger,
more memorable demonstration of the agent's dynamic retrieval than reading text, and is a
genuine creativity/demo differentiator.

**What it shows:** a small directed graph, current investigation only (not history across runs).
- **Nodes** = documents encountered so far in this investigation (from `plan`, `step`, and
  `decision` events).
- **Edges** = references, drawn using the new `triggered_by` field (Section 5.2) — an edge goes
  from the document that caused a search to the document(s) found by that search.
- **Node states**, in order:
  1. *Pending* — appears grayed out the moment the plan names a category to check, before it's
     actually been searched.
  2. *Active* — pulses/highlights while that step's Vultr call is in flight.
  3. *Resolved* — solid color once `documents_found` for that step arrives; hovering/clicking
     shows the document's `title` and `summary`.
  4. *Supporting* vs *investigated-only* — once the `decision` event arrives, nodes whose `id`
     appears in `citations` get a distinct ring/border (e.g. green); investigated nodes not in
     `citations` get a muted ring. This visually mirrors the confidence formula (supporting ÷
     total investigated) directly on the graph.

**Layout algorithm — deterministic, not physics-based (important for a stable live demo):**
- Column = step order. Column 0 = the goal/plan node. Column N = the Nth investigation step.
- Within a column, if a step's `documents_found` has more than one document, stack them
  vertically, evenly spaced.
- No force simulation, no drag-and-drop, no auto-layout library needed — compute fixed x/y
  positions directly from the SSE event order as it streams in. This guarantees the layout never
  jitters or reflows unpredictably during a live demo.
- Small dataset size (max 4 steps, 1-3 documents per step) means this fits comfortably without
  needing a heavyweight graph library — a simple SVG (or a lightweight React graph component if
  preferred) is enough.

**Where it lives in the UI:** side-by-side with `StepFeed` — graph on one side for the spatial
overview, text feed on the other for the narrative detail. Both are driven by the same SSE
stream, so they update in lockstep automatically; no separate data-fetching needed for the graph.

**What NOT to build here:** no physics/force-directed graph (e.g. full d3-force simulation), no
editable/draggable nodes, no view of past investigations layered into the same graph, no
zoom/pan complexity beyond what's needed to see 4-5 nodes clearly. Keep it deterministic and simple.

---

## 5. Data contracts (all three prompts must conform to these exactly)

### 5.1 Planner output
```json
{
  "goal": "Determine whether deprecating the Legacy Invoicing API is safe.",
  "investigation_plan": [
    {"id": 1, "check": "architecture_decisions", "reason": "Understand historical decisions related to this API."},
    {"id": 2, "check": "incidents", "reason": "Identify operational failures related to the API."}
  ]
}
```
`check` values must be exact category folder names (see Section 6), not free text.

### 5.2 Evaluator (per-step) output — UPDATED in v3

```json
{
  "stage": "incidents",
  "why": "ADR-014 referenced Incident-224.",
  "query": "INC-224",
  "documents_found": [{"id": "INC-224", "title": "...", "summary": "..."}],
  "finding": "API removal caused enterprise integration failures.",
  "continue": true,
  "next_search": {
    "collection": "customer_feedback",
    "query": "CF-091",
    "triggered_by": "INC-224"
  },
  "reason_for_next_search": "Incident report references a customer escalation."
}
```
`next_search` is a structured object consumed directly by code — never free text. The new
**`triggered_by`** field names the specific document `id` (from this step's `documents_found`)
whose `references` led to the next search — this is what lets the frontend draw an exact edge
instead of approximating one. When `continue` is `false`, `next_search` and
`reason_for_next_search` must be `null`.

### 5.3 Decision output
```json
{
  "decision": "Reject",
  "confidence": 0.75,
  "reasoning": ["Historical failure found", "Enterprise customer dependency", "Policy approval missing"],
  "citations": ["ADR-014", "INC-224", "POL-03"],
  "actions": ["Create Jira Ticket", "Notify Platform Owner"],
  "owner": "Sarah Khan"
}
```
**Confidence formula (deterministic, not model-guessed):** supporting sources ÷ total sources
investigated. Compute this in Python from the investigation history, not by asking the model
for a number.

### 5.4 Action output
```json
{"tool": "create_ticket", "status": "success", "artifact": "ticket_239.json", "memo": "memo_239.md", "owner": "Sarah Khan"}
```

---

## 6. Dataset

See `DATASET_SPEC.md` (v2) for the full folder structure, schema, named cast, and the two
mandatory reference chains. Key points relevant here: 35-45 total documents, two required
acyclic chains (Scenario A → Reject, Scenario B → Approve), 15-26 unrelated breadth documents.
The acyclic requirement is now load-bearing for the graph view (Section 4.1), not just for
retrieval correctness.

---

## 7. Backend implementation notes

- Plain Python loop for the investigation cycle, capped at **4 steps hard maximum** regardless
  of model output, enforced in code.
- Keyword search (simple term matching across title/content/summary) is sufficient — no
  embeddings, no vector database.
- Stream every stage over SSE from a single `/investigate` endpoint: events in order are `plan`,
  `step` (repeated), `decision`, `action`, `done`. On any exception, emit an `error` event rather
  than letting the stream die silently.
- Ensure every `step` event includes enough document ID information (via `documents_found` and
  `next_search.triggered_by`) for the frontend to build the graph without additional API calls.
- Write the ticket artifact as a real file, plus a short plain-English memo file (3-4 sentences:
  goal, decision, key evidence, action taken).
- CORS: allow all origins for the hackathon demo.

---

## 8. Demo script (rehearse this verbatim, don't improvise it live)

**Opening (15 seconds):**
"Most enterprise AI tools answer questions after the fact. DecisionForge investigates before a
decision is made. It's a horizontal decision-investigation engine — the same plan/retrieve/
decide/act loop applies whether the proposal is a telecom network change, a finance covenant
question, or, in our demo, an internal API deprecation. It plans an investigation, dynamically
decides what evidence to retrieve next based on what it discovers, grounds every conclusion in
cited documents, and takes a real follow-up action."

**Scenario A (Reject) — primary demo:**
Type: "Deprecate the Legacy Invoicing API" → show plan appearing → **point to the graph as nodes
light up live, branching at INC-224 into two parallel sources** → show each step's Why/Found/Next
in the text feed alongside it → show Reject decision with confidence and citations, and point out
the cited nodes now ringed on the graph → show the ticket file and memo actually being created.

**Scenario B (Approve) — if asked, or to show balance:**
Type: "Add dark mode to the internal dashboard" → same flow, resolves to Approve, demonstrating
the system isn't biased toward rejection.

**If asked "how is confidence calculated?":**
"It's a transparent, deterministic heuristic — supporting sources divided by total sources
investigated — not a number the model invented. You can actually see it on the graph: the ringed
nodes are the ones that supported the decision, the muted ones were investigated but weren't
decisive. Here, 3 of 4 sources supported this conclusion."

**If asked "why is this not RAG?":**
"Because retrieval is not the answer — it's one tool inside a loop. The next search is chosen by
the model based on what it just found, not a fixed sequence. You can watch it happen on the
graph — it doesn't know the whole chain up front, it discovers it one branch at a time. A basic
RAG app searches once and answers; we plan, investigate iteratively, decide, and act."

**If asked "why aren't you using VultronRetriever?":**
"Our documents are structured text records, not scanned pages — VultronRetriever is a visual
document retriever built for PDFs, slides, and scans with layout and tables. Serving it also
needs GPU inference, which isn't available for this event. We route all reasoning through Vultr
Serverless Inference's chat models instead — the right fit for our data and the event's
constraints."

**If a judge wants to try their own input:** have Scenario B ready as the fallback rather than
accepting arbitrary text — "the demo dataset is scoped to this fictional company's history, let
me show you how it handles a different scenario within that world."

---

## 9. What NOT to build

User authentication, multi-tenant/multi-company support, admin dashboards, analytics pages, a
vector database, LangGraph or any agent framework, Framer Motion or animation libraries, real
(non-mocked) Jira/Slack API integration, VultronRetriever or any GPU-hosted model, a
physics/force-directed graph library, an editable or multi-run-history graph view, more than the
two rehearsed demo scenarios.

---

## 10. Project structure

```
decisionforge/
├── README.md
├── .env.example                  # VULTR_API_KEY, VULTR_MODEL
├── .gitignore
│
├── data/                          # the fictional dataset — see DATASET_SPEC.md
│   ├── architecture_decisions/
│   ├── incidents/
│   ├── customer_feedback/
│   ├── policies/
│   ├── jira_history/
│   ├── slack/
│   └── meetings/
│
├── backend/
│   ├── requirements.txt
│   ├── main.py                    # FastAPI app, /investigate SSE endpoint
│   ├── vultr_client.py            # thin wrapper around chat.completions
│   ├── document_store.py          # load + keyword search + reference-following
│   ├── prompts.py                 # planner / evaluator / decision prompt templates
│   ├── agent.py                   # plan() → loop() → decide() → act()
│   ├── confidence.py              # deterministic confidence formula
│   ├── outputs/                   # generated ticket_*.json + memo_*.md land here
│   └── scripts/
│       └── run_investigation.py   # standalone CLI runner
│
└── frontend/
    ├── package.json
    ├── index.html
    └── src/
        ├── App.jsx
        ├── components/
        │   ├── PlanView.jsx
        │   ├── StepFeed.jsx
        │   ├── InvestigationGraph.jsx   # NEW — see Section 4.1
        │   ├── DecisionCard.jsx
        │   └── ActionResult.jsx
        └── lib/
            └── sse.js              # EventSource wrapper
```

---

## 11. Build order for Codex

1. Claim hackathon credits (Section 3.0) and confirm they show in your Vultr account.
2. Confirm Vultr credentials work: provision subscription, retrieve inference API key, hit
   `/v1/chat/models` and `/v1/models`, confirm `qwen2.5-32b-instruct` (or fallback) is available,
   run one test chat completion.
3. Generate the dataset per `DATASET_SPEC.md`; manually trace both chains and confirm acyclic.
4. Implement document store (load + keyword search + reference-following) against the dataset.
5. Implement the three prompts exactly matching the schemas in Section 5, including the new
   `triggered_by` field.
6. Implement the agent loop (`plan → iterative retrieve/evaluate → decide → act`) as a
   standalone script runnable from the terminal, independent of any web framework.
7. Verify both Scenario A and Scenario B resolve correctly end-to-end via the standalone script
   before touching FastAPI.
8. Wrap the loop in a FastAPI SSE endpoint.
9. Build the React frontend: `PlanView`, `StepFeed`, `DecisionCard`, `ActionResult` first
   against the real SSE stream, then `InvestigationGraph` (Section 4.1) using the deterministic
   layout algorithm — no physics library.
10. Run both scenarios end-to-end, live, at least five times each, watching the graph render
    correctly each time. Fix anything that breaks.
11. Rehearse the demo script in Section 8 out loud, timed under 4 minutes, including pointing at
    the graph at the moments called out.
