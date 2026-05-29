# Frontend Implementation Plan

This document is the **design** for the MVP frontend. It contains no application code. It defines folder structure, the React Flow architecture, the component hierarchy, the state-management strategy, the TypeScript contracts, and the API integration plan.

It is scoped to the current MVP boundary only:

```text
Diagram + Description
-> Intent Graph
-> Generated Workflow Prompt
```

Everything past prompt generation (workflow JSON, framework exporters, execution runtime, auth, collaboration) is explicitly out of scope and appears here only as TODO markers so the structure does not have to be rewritten when those phases arrive.

---

## 1. Design Principles For The Frontend

These follow directly from `CLAUDE.md` and `docs/mvp.md` and constrain every decision below.

1. **The diagram is input, not the product.** The canvas captures structure and description. The Intent Graph (returned by the backend) is the durable artifact the UI must render and let a human inspect and revise.
2. **The Intent Graph schema is not finalized yet.** `docs/intent-graph.md` lists candidate fields, and the four examples in `docs/examples.md` use *different* key sets (`dependencies`, `routing_rules`, `human_checkpoints`, `workflow_steps`, `output`, ...). The frontend must render the graph as a typed but **section-driven** artifact, not assume one rigid shape. See §6.
3. **Contracts before implementation.** Types and the API client are designed first; UI is built against them. The backend contract (`POST /diagrams:interpret`, `POST /intent-graphs:generate-prompt`) is currently a placeholder — the frontend ships against a typed client with a mock adapter until the real endpoints exist.
4. **No premature abstraction.** No generic plugin system, no global event bus, no state library until local state demonstrably hurts. One workspace, three panels, one request flow.
5. **Explainability is a first-class UI requirement.** Generated prompts must be traceable to graph elements (`docs/mvp.md` Phase 2 success criteria), and graph elements should be traceable to diagram nodes. The component tree and types reserve space for `sourceRefs` / traceability even before the backend populates them.
6. **Accessibility from the start.** The canvas and its controls are interactive; the components README already calls for an a11y checklist. Keyboard operability and labeled controls are part of the component contract, not a later pass.

---

## 2. The MVP User Flow (what the UI must support)

A single-screen, three-stage workspace driven by one linear flow:

```text
[1] Author          [2] Interpret           [3] Generate
─────────────       ──────────────          ─────────────
Draw diagram   ->   Submit diagram +   ->   Generate prompt
+ write             description to          from the (possibly
description         backend; receive        edited) Intent Graph;
                    Intent Graph;           review prompt with
                    inspect + edit it       traceability, copy out
```

Key UX facts that shape the architecture:
- Stages are **sequential but revisitable**. Editing the diagram invalidates a previously generated graph; editing the graph invalidates a previously generated prompt. The state model must track this staleness explicitly (§5).
- Each backend call is **async and fallible**. Every async artifact needs the full `idle | loading | success | error` lifecycle, surfaced in the UI.
- The graph is **human-editable** before prompt generation. This is a hard MVP requirement (`docs/mvp.md`: "The graph can be inspected and revised by a human"), so the Intent Graph is not read-only.

---

## 3. Folder Structure

Built on the existing Next.js App Router layout (`frontend/src/app`, `@/*` alias, `@xyflow/react` already a dependency). New directories are additive; nothing existing is restructured.

```text
frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx                    # exists — root layout
│   │   ├── page.tsx                      # exists — becomes the workspace entry (renders <WorkspaceProvider><Workspace/>)
│   │   └── globals.css                   # exists — add canvas + panel layout styles
│   │
│   ├── components/
│   │   ├── workspace/
│   │   │   ├── Workspace.tsx             # 3-panel layout shell + stage orchestration
│   │   │   ├── WorkspaceHeader.tsx       # title, stage indicator, primary actions
│   │   │   └── StageIndicator.tsx        # Author → Interpret → Generate progress/staleness
│   │   │
│   │   ├── diagram/                       # React Flow canvas (the "Author" stage)
│   │   │   ├── DiagramCanvas.tsx          # <ReactFlow> host; wires store to RF props
│   │   │   ├── DiagramToolbar.tsx         # add node, clear, fit-view, validation summary
│   │   │   ├── nodes/
│   │   │   │   ├── StepNode.tsx           # default workflow step node
│   │   │   │   ├── DecisionNode.tsx       # branch/routing node
│   │   │   │   └── nodeTypes.ts           # nodeTypes registry (stable object)
│   │   │   ├── edges/
│   │   │   │   └── edgeTypes.ts           # edgeTypes registry (default for MVP)
│   │   │   └── panels/
│   │   │       └── NodeInspectorPanel.tsx # edit selected node label/kind/notes
│   │   │
│   │   ├── description/                    # the natural-language intent input
│   │   │   └── DescriptionPanel.tsx        # textarea + guidance + char/validation hints
│   │   │
│   │   ├── intent-graph/                    # render + edit the returned Intent Graph
│   │   │   ├── IntentGraphPanel.tsx         # container: lifecycle states + layout
│   │   │   ├── IntentGraphView.tsx          # section-driven renderer (see §6)
│   │   │   ├── sections/
│   │   │   │   ├── GoalSection.tsx
│   │   │   │   ├── ActorsSection.tsx
│   │   │   │   ├── DependenciesSection.tsx
│   │   │   │   ├── RulesSection.tsx          # rules / routing_rules / constraints
│   │   │   │   ├── HumanCheckpointsSection.tsx
│   │   │   │   ├── OutputSection.tsx
│   │   │   │   └── UnknownSection.tsx        # forward-compat: render unmapped keys read-only
│   │   │   └── GraphSourceToggle.tsx         # structured view <-> raw JSON view
│   │   │
│   │   ├── prompt/                            # the "Generate" stage output
│   │   │   ├── PromptPanel.tsx                # container: lifecycle states + layout
│   │   │   ├── PromptPreview.tsx              # rendered prompt with section anchors
│   │   │   └── PromptActions.tsx             # copy, regenerate, (TODO: download)
│   │   │
│   │   └── common/                            # small shared primitives (no design system yet)
│   │       ├── AsyncBoundary.tsx              # renders idle/loading/error/success uniformly
│   │       ├── Panel.tsx                      # titled panel frame
│   │       ├── Button.tsx
│   │       └── EmptyState.tsx
│   │
│   ├── state/
│   │   ├── workspaceStore.ts                  # the single workspace store (see §5)
│   │   ├── WorkspaceProvider.tsx              # context provider + hook export
│   │   └── selectors.ts                       # derived state (isGraphStale, canGenerate, ...)
│   │
│   ├── lib/
│   │   ├── api-client.ts                      # exists — extend into typed client (see §7)
│   │   ├── api/
│   │   │   ├── endpoints.ts                    # path constants + request/response wiring
│   │   │   ├── mockAdapter.ts                  # deterministic fixtures until backend is live
│   │   │   └── http.ts                         # fetch wrapper: errors, JSON, base URL
│   │   ├── diagram/
│   │   │   ├── serialize.ts                     # RF nodes/edges  <->  DiagramPayload (§4)
│   │   │   └── validate.ts                      # client-side diagram validation rules
│   │   └── id.ts                                # id generation for nodes/edges
│   │
│   └── types/
│       ├── intent.ts                            # exists — replace placeholder (see §6)
│       ├── diagram.ts                           # RF + DiagramPayload contracts (§4)
│       ├── prompt.ts                            # WorkflowPrompt contract
│       └── api.ts                               # request/response envelopes + error shape
│
├── package.json                                 # exists — see §8 for dependency decision
└── tsconfig.json                                # exists — @/* alias already configured
```

**Why this shape**
- Folders mirror the **flow stages** (`diagram`, `description`, `intent-graph`, `prompt`) rather than technical layers, so each phase of the MVP has an obvious home and downstream phases (workflow JSON, exports) become new sibling folders without disturbing these.
- `state/`, `lib/`, `types/` are kept as thin, explicit seams — the contracts the rest of the app is built against.
- `common/` holds only the few primitives this MVP needs. It is **not** a design system; that abstraction is deferred until there is enough UI to justify it.

---

## 4. React Flow Architecture

React Flow (`@xyflow/react` v12) is the canvas for the **Author** stage. It is used purely for input capture — diagram structure that gets serialized into a backend request. It is never the semantic source of truth.

### 4.1 Ownership of canvas state

- The canvas's `nodes` and `edges` are owned by the **workspace store** (§5), not by React Flow's internal uncontrolled state. This keeps the diagram inspectable by serialization and validation logic, and lets staleness tracking observe edits.
- `<ReactFlow>` runs in **controlled mode**: `nodes`, `edges`, `onNodesChange`, `onEdgesChange`, `onConnect` are wired to store actions. `applyNodeChanges` / `applyEdgeChanges` from the library are used inside the store reducers so we keep React Flow's change semantics without ceding ownership.
- `<ReactFlowProvider>` wraps the canvas subtree so React Flow hooks (e.g. `useReactFlow`, `fitView`) are available to the toolbar and inspector without prop drilling.

### 4.2 Node and edge model

MVP keeps the node taxonomy intentionally small — just enough to express the example workflows in `docs/examples.md` (linear chains, a branch/routing point, human checkpoints):

| Node kind   | Purpose                                  | Maps to Intent Graph concept (later) |
|-------------|------------------------------------------|--------------------------------------|
| `step`      | A unit of work / actor responsibility    | actor / task                         |
| `decision`  | A branch or routing point                | routing_rules / decision             |
| `human`     | A human review / approval checkpoint     | human_checkpoints                    |

- Custom node components live in `components/diagram/nodes/`. `nodeTypes.ts` exports a **module-level constant** registry (React Flow requires `nodeTypes`/`edgeTypes` to be referentially stable — defining them inline causes remounts and warnings).
- Each node's editable semantic payload lives in `node.data` (typed in §4.4), not in the visual position. Position is layout only.
- Edges use the **default edge type** for the MVP. A custom `edgeTypes.ts` registry exists but starts with only the default, reserving the seam for labeled/conditional edges when routing rules need them. Edge labels (e.g. branch conditions) are captured in `edge.data` when present.

### 4.3 Canvas features (in scope vs deferred)

In scope for MVP:
- Add node (via toolbar), connect nodes, move nodes, select node, edit selected node via `NodeInspectorPanel`, delete node/edge, fit-view, clear canvas.
- A small set of built-in plugins: `Background`, `Controls`, `MiniMap` (MiniMap optional — include only if it does not clutter the three-panel layout).
- Client-side validation surfaced in the toolbar (§ validate.ts): e.g. "no orphan nodes", "exactly one start", "no empty labels". Validation is advisory, not blocking, but `canInterpret` (§5) requires zero blocking errors.

Deferred (TODO markers in code, not built now):
- Auto-layout / dagre, grouping/subflows, copy-paste, undo-redo history, multi-select bulk edit, custom connection validation, diagram persistence/load. These are real future needs but none are required to prove the semantic loop.

### 4.4 Diagram serialization contract

The bridge between React Flow and the backend is `lib/diagram/serialize.ts`. React Flow's raw `Node`/`Edge` objects carry view concerns (absolute positions, measured dimensions, selection/drag flags) that must **not** leak into the semantic request. Serialization produces a clean `DiagramPayload`:

```text
React Flow state                      DiagramPayload (sent to backend)
─────────────────                     ────────────────────────────────
Node {                                {
  id, type, position,        ──>        nodes: [{ id, kind, label, notes? }],
  data:{ label, kind, ... }            edges: [{ id, source, target, label? }]
}                                     }
Edge { id, source, target,  ──>       // positions/dimensions intentionally dropped:
       data:{ label } }               // the backend interprets meaning, not layout
```

- Round-trip note: for the MVP we do **not** need to reconstruct exact layout from the payload, because the diagram is input only and is not persisted server-side yet. `serialize.ts` is one-directional (RF → payload). A `deserialize` stub is added with a TODO for when saved diagrams return.
- Positions are dropped from the semantic payload deliberately; if the backend later wants layout hints, they belong in a separate optional `layout` field, never mixed into semantic node data.

---

## 5. State Management Strategy

### 5.1 Decision: local store, no new library

The MVP has **one screen, one workspace, one in-flight request flow**. The state is naturally co-located. Per `CLAUDE.md` ("Prefer boring infrastructure", "Do not introduce ... premature abstractions", "Avoid adding dependencies without a clear near-term purpose"), the plan is:

> **A single `useReducer`-based workspace store, exposed through React Context (`WorkspaceProvider`), with derived values computed by pure selectors.**

No Redux, no Zustand, no Jotai for the MVP. React Flow already ships its own internal store (Zustand) for canvas interactions; we layer our semantic store on top. If, in a later phase, multiple screens or server-cache concerns appear, this store is small enough to migrate to Zustand or to introduce React Query for the async slice — that is recorded as a TODO, not pre-built.

> Trade-off acknowledged: `useReducer` + Context can cause broad re-renders. With three panels and a modest store this is a non-issue. The provider is split (state context vs dispatch context) and selectors are memoized so panels subscribe narrowly. If profiling later shows re-render pressure, that is the trigger to adopt a selector-based external store — explicitly deferred, not done now.

### 5.2 Store shape

```text
WorkspaceState
├── diagram
│   ├── nodes: DiagramNode[]            # React Flow nodes (controlled)
│   ├── edges: DiagramEdge[]            # React Flow edges (controlled)
│   └── selectedId: string | null
├── description
│   └── text: string
├── intentGraph
│   ├── status: AsyncStatus            # idle | loading | success | error
│   ├── data: IntentGraph | null       # last successfully generated graph
│   ├── edited: boolean                # has the human modified it since generation
│   └── error: ApiError | null
├── prompt
│   ├── status: AsyncStatus
│   ├── data: WorkflowPrompt | null
│   └── error: ApiError | null
└── meta
    ├── graphStale: boolean            # diagram/description changed after graph gen
    └── promptStale: boolean           # graph changed after prompt gen
```

### 5.3 Actions (reducer events)

Grouped by stage; names are illustrative:

- Diagram: `diagram/nodesChanged`, `diagram/edgesChanged`, `diagram/connect`, `diagram/addNode`, `diagram/updateNodeData`, `diagram/deleteSelection`, `diagram/selectNode`, `diagram/clear`
- Description: `description/setText`
- Intent graph (async): `graph/generateRequested`, `graph/generateSucceeded`, `graph/generateFailed`, `graph/edited` (manual edit), `graph/reset`
- Prompt (async): `prompt/generateRequested`, `prompt/generateSucceeded`, `prompt/generateFailed`, `prompt/reset`

**Staleness rules (the part that keeps the flow honest):**
- Any `diagram/*` mutating action or `description/setText` sets `meta.graphStale = true` if a graph already exists.
- A successful `graph/generateSucceeded` clears `graphStale` and sets `promptStale = true` if a prompt already exists.
- `graph/edited` sets `promptStale = true`.
- A successful `prompt/generateSucceeded` clears `promptStale`.

These flags drive non-blocking "out of date — regenerate" banners in the graph and prompt panels.

### 5.4 Derived state (selectors.ts)

Pure functions over `WorkspaceState`, so components never recompute ad hoc:
- `canInterpret(state)` → diagram has ≥1 node, passes blocking validation, and `intentGraph.status !== 'loading'`.
- `canGeneratePrompt(state)` → `intentGraph.data != null` and `prompt.status !== 'loading'`.
- `isGraphStale(state)`, `isPromptStale(state)` → expose `meta` flags with intent-revealing names.
- `diagramValidation(state)` → `{ errors, warnings }` from `lib/diagram/validate.ts`.

### 5.5 Where async lives

Async calls are **not** performed inside the reducer (reducers stay pure). They live in thin action-creator hooks (e.g. `useGenerateIntentGraph`) inside `state/` that:
1. read current state, build the request via `serialize.ts`,
2. dispatch `*/generateRequested`,
3. call the typed API client (§7),
4. dispatch `*/generateSucceeded | */generateFailed`.

This keeps the data flow one-directional and testable: reducer is pure, the hook is the only side-effecting seam.

---

## 6. TypeScript Types (contracts)

All shared contracts live in `src/types/`. They replace the current placeholder in `frontend/src/types/intent.ts`. These are **design intent**, written here as specifications; the actual `.ts` files are produced in implementation.

### 6.1 The central tension: the Intent Graph schema is not frozen

`docs/intent-graph.md` enumerates *candidate* fields. The four examples in `docs/examples.md` are deliberately non-uniform. So the frontend type must:
- be **typed enough** to render known sections with real components, but
- **not crash or hide data** when the backend returns keys the UI does not yet model (forward compatibility), and
- carry a **`version`** discriminator so the type can evolve (`IntentGraphV0`, then `V1`, ...) per the "versioned" design constraint.

**Strategy:** model a small set of *known, optional* sections as typed fields, plus a typed escape hatch for unmodeled content. Known sections get rich components; unknown keys render read-only via `UnknownSection` (§3). This honors "keep data models explicit and readable" while not hard-coding a shape the backend has not committed to.

```text
types/intent.ts  (design — IntentGraphV0)
────────────────────────────────────────
IntentGraph (discriminated by version)
  version: "v0"
  goal: string                          # required across all examples
  actors?: Actor[]                      # { name; responsibility? }
  dependencies?: Dependency[]           # { from; to }
  rules?: string[]                      # free-form business rules
  routingRules?: RoutingRule[]          # { condition; target }
  constraints?: string[]
  humanCheckpoints?: HumanCheckpoint[]  # { stage; note? }
  workflowSteps?: string[]
  output?: { type: string; notes?: string }
  sourceRefs?: SourceRef[]              # traceability -> diagram node/edge ids
  extra?: Record<string, unknown>       # forward-compat escape hatch (UnknownSection)
```

- Field names are normalized to camelCase on the frontend; the API layer (§7) maps backend snake_case (`routing_rules`, `human_checkpoints`) to these. The mapping is the single place schema drift is absorbed.
- `sourceRefs` is reserved now even though the backend placeholder does not emit it, because traceability is a stated MVP success criterion and retrofitting it into rendered sections later is costly.
- Every section field is optional. The renderer iterates a known-section list and skips absent ones — this is why `IntentGraphView` is "section-driven" rather than a fixed template.

### 6.2 Diagram contracts (types/diagram.ts)

```text
DiagramNodeKind = "step" | "decision" | "human"

DiagramNodeData            # lives in React Flow node.data
  label: string
  kind: DiagramNodeKind
  notes?: string

DiagramNode = Node<DiagramNodeData>      # @xyflow/react Node, parameterized
DiagramEdgeData = { label?: string }
DiagramEdge = Edge<DiagramEdgeData>

DiagramPayload             # serialized, sent to backend (§4.4)
  nodes: { id; kind; label; notes? }[]
  edges: { id; source; target; label? }[]
```

### 6.3 Prompt contract (types/prompt.ts)

```text
WorkflowPrompt
  text: string                 # the full generated prompt (copyable)
  sections?: PromptSection[]    # optional structured breakdown for traceability
PromptSection
  title: string                # e.g. "Roles", "Execution Order"
  body: string
  sourceRefs?: SourceRef[]     # which graph elements produced this section
```

Rendering both `text` and optional `sections` lets the UI show a copyable prompt now and a traceable, section-anchored view as the backend enriches output — without a later type change.

### 6.4 API envelopes + errors (types/api.ts)

```text
AsyncStatus = "idle" | "loading" | "success" | "error"

ApiError
  code: string                 # machine-readable
  message: string              # human-readable
  details?: unknown

InterpretDiagramRequest  = { diagram: DiagramPayload; description: string }
InterpretDiagramResponse = { intentGraph: IntentGraph }

GeneratePromptRequest    = { intentGraph: IntentGraph }
GeneratePromptResponse   = { prompt: WorkflowPrompt }
```

These mirror the planned backend contract stubs called for in `CLAUDE.md` ("Add API contract stubs for diagram submission and intent graph generation"). They are the frontend's half of that contract and should be kept in sync with the Pydantic models when the backend implements them.

---

## 7. API Integration Plan

### 7.1 Current reality

`frontend/src/lib/api-client.ts` only resolves a base URL from `NEXT_PUBLIC_API_BASE_URL` (default `http://localhost:8000`). The backend (`backend/app/api/router.py`) exposes only `GET /health`; intent-graph generation is a placeholder service. So the frontend cannot yet call a real interpretation endpoint.

### 7.2 Plan: typed client + mock adapter, swappable by config

Build the integration in three layers so the UI can be developed and demoed before the backend is ready, then flip to live with no UI changes:

```text
UI / state hooks
   │  (typed request/response from types/api.ts)
   ▼
lib/api/endpoints.ts        # interpretDiagram(), generatePrompt() — typed funcs
   │
   ▼
lib/api/http.ts             # fetch wrapper: base URL, JSON, error normalization,
   │                        # snake_case<->camelCase mapping, abort/timeout
   ├──────────────► real FastAPI backend   (when endpoints exist)
   └──────────────► lib/api/mockAdapter.ts (deterministic fixtures from docs/examples.md)
```

- A single switch (env var, e.g. `NEXT_PUBLIC_API_MODE=mock|live`, defaulting to `mock` until the backend lands) selects the adapter. Everything above `endpoints.ts` is identical in both modes.
- `mockAdapter.ts` returns the **exact example graphs/prompts from `docs/examples.md`** keyed by simple heuristics on the description, so the full UI flow (loading → graph render → edit → prompt) is exercisable end-to-end immediately and serves as living fixtures for the eventual real contract.
- `http.ts` is the **single place** that: prefixes the base URL, sets headers, parses JSON, maps backend field casing to the frontend `IntentGraph` shape (§6.1), normalizes failures into `ApiError`, and supports `AbortController` (so a stale in-flight interpret can be cancelled when the user edits again).

### 7.3 Planned endpoints (frontend's expectation of the backend)

| Operation        | Method + path                        | Request                    | Response                    |
|------------------|--------------------------------------|----------------------------|-----------------------------|
| Interpret diagram | `POST /diagrams:interpret`           | `InterpretDiagramRequest`  | `InterpretDiagramResponse`  |
| Generate prompt   | `POST /intent-graphs:generate-prompt`| `GeneratePromptRequest`    | `GeneratePromptResponse`    |
| Health (exists)   | `GET /health`                        | —                          | `{ status }`                |

Paths are a proposal to align with the backend; the colon-verb style keeps them action-oriented and is recorded here so the Pydantic contracts can match. These are **not** built in this plan — they are the contract the mock implements and the live client will call.

### 7.4 Server vs client components

- `layout.tsx` stays a server component. The workspace is interactive (React Flow, local store, event handlers), so `Workspace.tsx` and everything under it are **client components** (`"use client"`). `page.tsx` remains a thin server component that renders the client `WorkspaceProvider` + `Workspace`.
- All API calls happen **client-side** from the state hooks against the FastAPI service. No Next.js route handlers / server actions are introduced for the MVP — there is no auth, secret, or SSR-data concern that would justify a backend-for-frontend layer yet. (Recorded as a TODO for when auth or rate-limiting arrives.)

### 7.5 Error, loading, and empty states

Every async surface uses the shared `AsyncBoundary` (§3) so the four states render consistently:
- **idle** → guidance / empty state ("Draw a diagram and describe it to generate an Intent Graph").
- **loading** → inline progress in the target panel; the triggering button shows a busy state and is disabled.
- **error** → `ApiError.message` with a retry affordance; previous successful data is retained, not cleared.
- **success** → the rendered graph / prompt, plus a staleness banner if `meta` flags are set.

---

## 8. Dependency Decision

`package.json` currently includes only Next 15, React 19, and `@xyflow/react` v12. Per `CLAUDE.md` ("Avoid adding dependencies without a clear near-term purpose"):

- **No new runtime dependencies are required for the MVP.** State is `useReducer` + Context; styling continues via `globals.css` / CSS modules; fetch is native.
- Candidate libraries (Zustand, React Query/TanStack Query, a component library, a graph-layout lib like dagre) are **explicitly deferred** with TODO markers and a recorded trigger condition for each (multi-screen state, server-cache complexity, design-system need, auto-layout need). None is justified by the single-screen semantic loop.

---

## 9. Implementation Sequencing (suggested, for when code begins)

Thin vertical slices, mirroring `docs/mvp.md`'s incremental strategy. Each slice is independently demoable.

1. **Contracts**: `types/` (intent, diagram, prompt, api) + `lib/api` (`http`, `endpoints`, `mockAdapter`). No UI yet. Provable via type-check + a tiny call to the mock.
2. **Store**: `state/workspaceStore.ts`, `WorkspaceProvider`, `selectors`. Reducer is unit-test-shaped (pure).
3. **Author stage**: `DiagramCanvas` (controlled React Flow) + custom nodes + `serialize.ts` + `validate.ts` + `DescriptionPanel`. Output: a valid `DiagramPayload` visible in dev.
4. **Interpret stage**: wire `useGenerateIntentGraph` → mock → `IntentGraphPanel` / section renderer, including edit + staleness. Output: edit a graph from a drawn diagram.
5. **Generate stage**: `useGeneratePrompt` → mock → `PromptPanel` with copy + traceability anchors. Output: the full `Diagram → Graph → Prompt` loop on mock data.
6. **Live flip**: implement `http.ts` live branch against the real FastAPI endpoints once they exist; set `NEXT_PUBLIC_API_MODE=live`. No UI changes expected.

---

## 10. Explicitly Out Of Scope (TODO markers only)

Carried here so the structure does not get rebuilt later, but **none are implemented in the MVP**:

- Workflow JSON view/editor (Phase 3) → future `components/workflow-json/`, `types/workflow.ts`.
- Framework export UI — LangGraph, CrewAI, AutoGen, Langflow, Flowise (Phase 4) → future `components/exports/`.
- Execution runtime, run state, traces, approvals (Phase 5).
- Auth, organizations, billing, team management, marketplace.
- Diagram persistence/versioning, load existing diagrams, undo-redo history.
- Auto-layout, grouping/subflows, collaboration/multiplayer on the canvas.
- A formal design system / theming beyond the few `common/` primitives.
- Next.js route handlers / server actions / BFF layer.
- Client-side telemetry, analytics, and evaluation harness UI.

---

## 11. Open Questions To Resolve With The Backend

These block finalizing the contracts and should be settled before slice 6 (live flip):

1. **Intent Graph schema (`IntentGraphV0`)** — which fields are required vs optional, and the canonical key names. Frontend currently normalizes the four example shapes; the backend must commit to one schema (`docs/intent-graph.md` TODO).
2. **Field casing** — confirm backend emits snake_case so the mapping layer in `http.ts` is correct (or agree on camelCase end-to-end).
3. **Traceability** — will the backend populate `sourceRefs` linking graph elements (and prompt sections) back to diagram node/edge ids? The UI reserves space for it; the backend decides when it is filled.
4. **Endpoint paths/verbs** — confirm `POST /diagrams:interpret` and `POST /intent-graphs:generate-prompt` (or agree on alternatives) so the Pydantic contracts and the typed client match.
5. **Prompt response shape** — plain `text` only, or `text` + structured `sections`? The UI renders either; confirming lets us enable section anchoring.

---

## TODO

- Confirm the five open questions in §11 with the backend owner.
- Produce `types/*.ts` from the §6 specifications once `IntentGraphV0` is drafted in `docs/intent-graph.md`.
- Add a frontend accessibility checklist (per `components/README.md`) covering canvas keyboard operation and labeled controls.
- Decide whether MiniMap is kept in the three-panel layout (§4.3).
- Revisit the state-library and dependency deferrals (§5.1, §8) only if a recorded trigger condition is hit.
