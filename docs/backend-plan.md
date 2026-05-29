# Backend Implementation Plan

This document is the **design** for the MVP backend. It contains no application code. It defines the FastAPI folder structure, the API contracts, the Pydantic schemas, the Intent Graph service design, the prompt generation service design, and the database schema.

It is the backend half of the contract already committed to in `docs/frontend-plan.md`. Where that document made a promise (endpoint paths, request/response envelopes, `IntentGraphV0` field shape, snake_case wire format, reserved `sourceRefs` traceability), this document is obligated to match it. The five "Open Questions To Resolve With The Backend" in `frontend-plan.md` §11 are answered here in §11.

It is scoped to the current MVP boundary only:

```text
Diagram + Description
-> Intent Graph
-> Generated Workflow Prompt
```

Everything past prompt generation (workflow JSON, framework exporters, execution runtime, auth, persistence beyond a minimal artifact log) is explicitly out of scope and appears here only as TODO markers so the structure does not have to be rewritten when those phases arrive (`CLAUDE.md`, `docs/mvp.md` phase roadmap).

---

## 1. Design Principles For The Backend

These follow directly from `CLAUDE.md`, `docs/mvp.md`, and `docs/architecture.md`, and constrain every decision below.

1. **The Intent Graph is the semantic source of truth.** Every endpoint, schema, and service exists to produce, validate, persist, or consume it. Prompt generation is a pure function of the graph (`docs/mvp.md` Phase 2: "Each prompt section can be traced back to graph elements").
2. **Contracts before implementation.** Pydantic models and route signatures are designed first; service internals are designed against them. This document defines the contract; code fills it in later.
3. **Framework-neutral graph.** No field in `IntentGraphV0` may assume LangGraph, CrewAI, AutoGen, Langflow, or Flowise (`docs/examples.md` "Example Design Principles"). Export targets are future compiler targets, not schema influences.
4. **Two seams, narrow and explicit.** The interpretation step (diagram + description → graph) and the generation step (graph → prompt) are the only two service boundaries. Each is one module with one public function. No generic pipeline, no plugin registry, no event bus (`CLAUDE.md`: "Keep service boundaries narrow", "Do not create generic plugin systems prematurely").
5. **Deterministic core, swappable interpreter.** Prompt generation must be deterministic and rule-based (testable with fixtures — `docs/mvp.md` Phase 3 success criterion applied early). Graph interpretation is the part that may eventually call an LLM; it sits behind an interface with a deterministic stub default so the whole loop is demoable and CI-testable without a network call or API key.
6. **Persistence is minimal and deferred-by-default.** `docs/architecture.md`: "Define tables after the Intent Graph schema stabilizes." The MVP runs correctly with **no** database. An optional, additive artifact-log schema is designed in §7 but is not on the request path — it is a write-through audit record, behind a feature flag, so the core loop never blocks on Postgres.
7. **Explainability and traceability are reserved, not forced.** `sourceRefs` (graph element → diagram node/edge id; prompt section → graph element) is modeled as optional from day one because retrofitting it is costly (`frontend-plan.md` §6.1, open question #3). The deterministic interpreter can populate it cheaply; the schema permits it; nothing requires it.
8. **Boring infrastructure.** Native FastAPI + Pydantic v2 + Starlette. No Celery, no Redis, no message broker, no ORM until persistence is real (`CLAUDE.md`: "Prefer boring infrastructure until product learning demands more").

---

## 2. The MVP Request Flow (what the backend must support)

A single linear transformation exposed as two independent, stateless POST operations plus a health probe:

```text
[ Author ]              [ Interpret ]                 [ Generate ]
diagram + description   POST /diagrams:interpret       POST /intent-graphs:generate-prompt
        │                       │                                │
        ▼                       ▼                                ▼
  DiagramPayload   ──►   InterpretationService   ──►   IntentGraphV0   ──►   PromptGenerationService   ──►   WorkflowPrompt
                         (validate + interpret)        (validated)          (deterministic, rule-based)
```

Facts that shape the design:

- **Both operations are stateless and independent.** The frontend owns the graph between calls and may have *edited* it (`frontend-plan.md` §5.2 `intentGraph.edited`). Therefore `generate-prompt` accepts a full `IntentGraphV0` in the request body and must **not** assume the graph it receives is one it previously produced. It re-validates on the way in.
- **No server-side session or workflow id is required for the MVP.** There is no "load my diagram" step yet (`frontend-plan.md` §4.4: diagram is input only, not persisted server-side). Statelessness is a feature, not a gap.
- **Every operation is fallible and must return a typed error envelope** the frontend already models as `ApiError { code, message, details? }` (`frontend-plan.md` §6.4). Validation failures, interpreter failures, and generation failures each map to a distinct, machine-readable `code`.
- **Casing.** The wire format is **snake_case** (answers `frontend-plan.md` open question #2). The frontend's `http.ts` maps snake_case ↔ camelCase; the backend stays idiomatic Python/Pydantic and emits snake_case JSON. This is also what every example in `docs/examples.md` already uses (`routing_rules`, `human_checkpoints`, `workflow_steps`).

The two operations are detailed as contracts in §4; the schemas they exchange are in §3; the structure that houses them is in §5.

---

## 3. Pydantic Schemas (the contracts)

All request/response/domain models are Pydantic v2 models living in `app/models/` (§5). They are **design intent** here, written as field specifications, not code. Conventions applied to every model:

- **snake_case field names** on the wire (§2). No `alias`/camelCase aliasing on the backend — the frontend absorbs casing (`frontend-plan.md` §7.2).
- **`extra="forbid"`** on request models (reject unknown input keys → a clear 422, no silent drift) and **`extra="allow"` is NOT used**; instead the graph model carries an explicit typed escape hatch (`extra: dict`, §3.2) so forward-compat is intentional rather than accidental.
- **Every domain field that any example omits is `Optional` with a default**, because the four canonical graphs in `docs/examples.md` are deliberately non-uniform. Only `goal` is universally present and therefore required.
- Models are grouped into four files: `intent_graph.py` (domain), `diagram.py` (input payload), `prompt.py` (output), `api.py` (request/response envelopes + error). `__init__.py` re-exports the public names.

### 3.1 Diagram input payload (`app/models/diagram.py`)

This is the backend mirror of `frontend-plan.md` §4.4 / §6.2. View concerns (positions, dimensions, selection) are intentionally **not** part of the payload — the backend interprets meaning, not layout.

```text
DiagramNodeKind  (enum: "step" | "decision" | "human")   # mirrors frontend node taxonomy (frontend-plan §4.2)

DiagramNode
  id: str                       # stable client id (used as a sourceRef target)
  kind: DiagramNodeKind
  label: str                    # non-empty (validator)
  notes: str | None = None

DiagramEdge
  id: str
  source: str                   # must reference an existing DiagramNode.id (validator, §6.3)
  target: str                   # must reference an existing DiagramNode.id (validator, §6.3)
  label: str | None = None      # e.g. a branch condition ("billing", "technical")

DiagramPayload
  nodes: list[DiagramNode]      # min_length enforced at the request layer, not here
  edges: list[DiagramEdge]
  # NOTE: no positions/dimensions/layout. If layout hints are ever needed they go in a
  # separate optional `layout` field, never mixed into semantic node data (frontend-plan §4.4).
```

### 3.2 `IntentGraphV0` — the semantic source of truth (`app/models/intent_graph.py`)

This **replaces** the current `IntentGraphPlaceholder`. Its field set is the union of the keys actually used across the four examples in `docs/examples.md`, plus a `version` discriminator and reserved traceability. It is the canonical answer to `docs/intent-graph.md`'s "Draft `IntentGraphV0`" TODO and to `frontend-plan.md` open question #1.

Field-by-field, with the example(s) that justify each (so the schema is grounded, not speculative):

```text
IntentGraphV0
  version: Literal["v0"] = "v0"          # discriminator; enables V1 later without breaking clients
  goal: str                              # REQUIRED — present in all 4 examples
  actors: list[Actor] = []               # all 4 examples
  dependencies: list[Dependency] = []    # example 1 (explicit ordering edges)
  rules: list[str] = []                  # example 1 ("price_change > 10%")
  routing_rules: list[RoutingRule] = []  # example 2 (billing/technical branch)
  constraints: list[str] = []            # example 2 ("urgent_requests_prioritized")
  human_checkpoints: list[HumanCheckpoint] = []   # example 3 (Approval)
  workflow_steps: list[str] = []         # example 3 (Upload/Review/Approval)
  output: OutputSpec | None = None       # example 4 (Executive Summary)
  schedule: str | None = None            # example 1 ("daily")
  source_refs: list[SourceRef] = []      # reserved traceability (frontend-plan §6.1, OQ#3)
  extra: dict[str, JsonValue] = {}       # forward-compat escape hatch (frontend UnknownSection)

Actor
  name: str                              # REQUIRED
  responsibility: str | None = None      # present in example 1, omitted in 2/3/4
  source_ref: str | None = None          # optional: originating diagram node id

Dependency
  from_: str   (wire name: "from")       # "from" is a Python keyword → field `from_`, serialization name "from"
  to: str
  # NOTE: this single field is the ONE place a backend alias is unavoidable (Python keyword).
  # It does not contradict the "no aliasing" rule in §3 — that rule is about casing, not keywords.

RoutingRule
  condition: str                         # e.g. "billing"
  target: str                            # e.g. "Billing Agent"

HumanCheckpoint
  stage: str                             # e.g. "Approval"
  note: str | None = None

OutputSpec
  type: str                              # e.g. "Executive Summary"
  notes: str | None = None

SourceRef
  element: str                           # which graph element this ref belongs to (e.g. actor name)
  diagram_node_id: str | None = None     # → DiagramNode.id
  diagram_edge_id: str | None = None     # → DiagramEdge.id
```

Design notes:

- **`version` as `Literal["v0"]`** lets the response self-describe and lets a future `IntentGraphV1` be added as a discriminated union without breaking the v0 client. This satisfies the "versioned" constraint in `docs/intent-graph.md`.
- **Collections default to `[]`, scalars to `None`.** A graph with only `goal` + `actors` (example 4 is close) is valid; the renderer skips empty sections (`frontend-plan.md` §6.1 "section-driven"). This is what keeps the non-uniform examples all valid against ONE schema.
- **`extra: dict[str, JsonValue]`** is the typed escape hatch the frontend's `UnknownSection` renders. It is explicit (not Pydantic `model_extra`) so that (a) it round-trips predictably, (b) interpreters can stash experimental keys without a schema bump, and (c) it never silently swallows a misspelled known field — unknown *top-level* request keys are still rejected by `extra="forbid"`; `extra` is only populated deliberately by the interpreter.
- **`source_refs` is a flat list** rather than embedded everywhere, with per-element `source_ref` on `Actor` as a convenience. Reserved now, populated by the deterministic interpreter where cheap (§6), left empty by anything that cannot trace. The frontend already reserves render space (`frontend-plan.md` §6.1).
- **Validation rules** (the "Define validation rules" TODO in `docs/intent-graph.md`) live in §6.3, not in the field list, because several are cross-field (e.g. every `routing_rules.target` and `dependencies.from/to` should resolve to a known actor name) and belong to the interpretation/validation service rather than the bare model.

### 3.3 Workflow prompt output (`app/models/prompt.py`)

Mirrors `frontend-plan.md` §6.3. Returns a copyable string AND an optional structured breakdown so the UI can show a plain prompt now and section-anchored traceability as the generator enriches output — without a later type change.

```text
WorkflowPrompt
  text: str                       # the full generated prompt (what the user copies)
  sections: list[PromptSection] = []   # structured breakdown; deterministic generator always fills this

PromptSection
  title: str                      # e.g. "Roles and Responsibilities", "Execution Order"
  body: str
  source_refs: list[SourceRef] = []    # which graph elements produced this section (traceability)
```

Note: unlike the frontend type where `sections` is `?optional`, the **backend deterministic generator always populates `sections`** (it builds `text` *from* the sections — §7). Emitting both is free and makes every prompt traceable by construction. The frontend may ignore `sections` and render `text` only.

### 3.4 Request / response envelopes (`app/models/api.py`)

Exact backend counterpart of `frontend-plan.md` §6.4. Thin wrappers so the contract is explicit and versionable, and so responses have room to grow (e.g. add `warnings` later) without changing the inner domain models.

```text
InterpretDiagramRequest
  diagram: DiagramPayload         # validator: nodes min_length=1 (mirrors frontend canInterpret)
  description: str                # validator: non-empty, trimmed

InterpretDiagramResponse
  intent_graph: IntentGraphV0
  warnings: list[str] = []        # non-blocking interpreter notes (e.g. "edge references unknown node")

GeneratePromptRequest
  intent_graph: IntentGraphV0     # full graph (possibly human-edited) — re-validated on entry

GeneratePromptResponse
  prompt: WorkflowPrompt
  warnings: list[str] = []
```

### 3.5 Error envelope (`app/models/api.py`)

One error shape for every non-2xx, matching the frontend's `ApiError` exactly (`frontend-plan.md` §6.4). Returned by a single exception handler (§9.2) so every failure looks identical to the client.

```text
ApiErrorBody
  code: str                       # machine-readable, stable; enumerated in §4.3
  message: str                    # human-readable, safe to display
  details: JsonValue | None = None   # optional structured context (e.g. list of field errors)

ApiErrorResponse
  error: ApiErrorBody
```

`details` deliberately carries no internal/stack information — only client-actionable context (e.g. which node id was orphaned). This also satisfies the org PHI/secret guardrail: error bodies never echo raw inputs verbatim beyond the offending structural identifiers.

---

## 4. API Contracts

### 4.1 Route table

These paths are the ones `frontend-plan.md` §7.3 already commits to. Adopting them verbatim answers open question #4.

| Operation         | Method + path                          | Request model             | Success | Response model              |
|-------------------|----------------------------------------|---------------------------|---------|-----------------------------|
| Interpret diagram | `POST /diagrams:interpret`             | `InterpretDiagramRequest` | `200`   | `InterpretDiagramResponse`  |
| Generate prompt   | `POST /intent-graphs:generate-prompt`  | `GeneratePromptRequest`   | `200`   | `GeneratePromptResponse`    |
| Health (exists)   | `GET /health`                          | —                         | `200`   | `{ status: "ok" }`          |

- **Colon-verb resource actions** (`:interpret`, `:generate-prompt`) are kept as agreed with the frontend. They are action-oriented operations on a resource, not CRUD, so the AIP-style custom-method form is a better fit than inventing fake REST nouns. FastAPI/Starlette route these as ordinary literal paths.
- **Both are `POST`** because both have request bodies and are non-idempotent in spirit (interpretation may later be model-backed and non-deterministic). They create no server resource in the MVP, hence `200` not `201`.
- `GET /health` is unchanged from the current scaffold and stays free of dependency checks until there is a dependency worth checking (§9.4 covers when that changes).

### 4.2 Status codes

| Code  | When                                                                                  |
|-------|---------------------------------------------------------------------------------------|
| `200` | Success.                                                                               |
| `422` | Request body fails Pydantic/contract validation (FastAPI default for request models). |
| `409` | Request is well-formed but the **graph is semantically invalid** (cross-field rules in §6.3 fail on `generate-prompt`, or the interpreter produced nothing usable). Distinct from 422 so the client can tell "your JSON was malformed" from "your graph doesn't make sense". |
| `502` | The interpretation backend (when LLM-backed in a later phase) is unavailable or returned an unparseable result. Not reachable with the default deterministic interpreter; reserved and documented now. |
| `500` | Unexpected/unhandled — caught by the catch-all handler, logged, returned as a generic `internal_error` with no internals leaked. |

All non-2xx bodies use `ApiErrorResponse` (§3.5).

### 4.3 Error code enumeration (the `code` field)

Stable, machine-readable strings the frontend can branch on. Defined once as a constant set (`app/core/errors.py`, §9.2):

| `code`                      | HTTP | Meaning / typical trigger                                              |
|-----------------------------|------|------------------------------------------------------------------------|
| `validation_error`          | 422  | Request schema invalid (missing `goal`, empty `description`, unknown key, empty diagram). |
| `diagram_invalid`           | 409  | Diagram is structurally unusable for interpretation (e.g. zero nodes survived validation, all edges dangling). |
| `intent_graph_invalid`      | 409  | `generate-prompt` received a graph failing cross-field rules (§6.3).   |
| `interpretation_failed`     | 502  | Model-backed interpreter error (future). Deterministic stub never emits this. |
| `prompt_generation_failed`  | 500  | Deterministic generator hit an unexpected state (should be impossible; defensive). |
| `internal_error`            | 500  | Catch-all.                                                             |

`validation_error` carries the FastAPI/Pydantic error list (field locations + messages) in `details` so the frontend can surface field-level feedback if it chooses.

### 4.4 Versioning

- **No URL version prefix yet** (`/v1/...`). The MVP has two endpoints and one consumer; a version prefix now is speculative structure (`CLAUDE.md`: avoid premature abstraction). The **schema** is versioned instead, via `IntentGraphV0.version` — that is where breaking change will actually originate.
- The seam for API versioning is nonetheless reserved: routers are mounted through one `api_router` aggregator (§5), so a future `/v1` prefix is a one-line change in `main.py`, not a sprawling refactor. Recorded as a TODO, not built.

### 4.5 OpenAPI

FastAPI generates the OpenAPI schema for free from the Pydantic models. This *is* the published, browsable contract (served at `/docs`, `/openapi.json`) and is the artifact the frontend's typed client should be diffed against when the live flip happens (`frontend-plan.md` §9 slice 6). No hand-written API spec is maintained separately — the models are the single source.

---

## 5. FastAPI Folder Structure

Built additively on the existing scaffold (`backend/app/{main,api,core,models,services}` already exist). Nothing existing is restructured; the placeholders named in `backend/README.md` "Planned Modules" are filled in. New files are marked `(new)`; existing files that get rewritten from placeholder to real contract are marked `(expand)`.

```text
backend/
├── app/
│   ├── __init__.py                      # exists
│   ├── main.py                          # exists — create_app(); add exception handlers + CORS (§9)
│   │
│   ├── api/
│   │   ├── __init__.py                  # exists
│   │   ├── router.py                    # exists (expand) — aggregator: includes system + v0 routers
│   │   └── routes/                      # (new) one module per resource, keeps router.py thin
│   │       ├── __init__.py              # (new)
│   │       ├── system.py                # (new) GET /health  (moved from router.py)
│   │       ├── diagrams.py              # (new) POST /diagrams:interpret
│   │       └── intent_graphs.py         # (new) POST /intent-graphs:generate-prompt
│   │
│   ├── models/                          # Pydantic contracts (§3)
│   │   ├── __init__.py                  # exists (expand) — re-export public models
│   │   ├── intent_graph.py              # exists (expand) — IntentGraphV0 + sub-models (replaces placeholder)
│   │   ├── diagram.py                   # (new) DiagramPayload, DiagramNode, DiagramEdge, DiagramNodeKind
│   │   ├── prompt.py                    # (new) WorkflowPrompt, PromptSection
│   │   └── api.py                       # (new) request/response envelopes + ApiError shapes
│   │
│   ├── services/                        # the two semantic seams (§6, §7)
│   │   ├── __init__.py                  # exists
│   │   ├── interpretation/              # (new) diagram + description -> IntentGraphV0
│   │   │   ├── __init__.py              # (new) exports get_interpreter() factory
│   │   │   ├── base.py                  # (new) IntentInterpreter Protocol (interface)
│   │   │   ├── deterministic.py         # (new) DeterministicInterpreter (default, no network)
│   │   │   └── validation.py           # (new) cross-field graph validation rules (§6.3)
│   │   ├── prompt_generation/           # (new) IntentGraphV0 -> WorkflowPrompt
│   │   │   ├── __init__.py              # (new) exports generate_prompt()
│   │   │   ├── generator.py             # (new) deterministic section assembly (§7)
│   │   │   └── sections.py              # (new) one pure builder per prompt section
│   │   └── intent_graph_service.py      # exists (expand) — thin facade delegating to interpretation/
│   │
│   ├── core/
│   │   ├── __init__.py                  # exists
│   │   ├── config.py                    # exists (expand) — add app/env/interpreter/persistence settings (§9.1)
│   │   ├── errors.py                    # (new) AppError hierarchy + error-code constants (§4.3, §9.2)
│   │   └── logging.py                   # (new) structured logging setup (§9.3)
│   │
│   └── db/                              # (new, OPTIONAL — behind a flag; not on the request path) (§8)
│       ├── __init__.py                  # (new)
│       ├── engine.py                    # (new) lazy connection helper (psycopg, already a dep)
│       └── artifacts.py                 # (new) write-through audit log for graphs/prompts
│
├── tests/
│   ├── test_health.py                   # exists
│   ├── test_models.py                   # (new) schema round-trip + the 4 examples validate
│   ├── test_interpretation.py           # (new) deterministic interpreter on the 4 example diagrams
│   ├── test_validation.py               # (new) cross-field rules (§6.3)
│   ├── test_prompt_generation.py        # (new) graph -> prompt, asserted against example prompts
│   ├── test_api_interpret.py            # (new) POST /diagrams:interpret contract + error cases
│   ├── test_api_generate_prompt.py      # (new) POST /intent-graphs:generate-prompt contract + errors
│   └── fixtures/                        # (new) the 4 examples as JSON, shared by tests + frontend mock
│       ├── example_01_competitor_monitoring.json
│       ├── example_02_support_routing.json
│       ├── example_03_compliance_review.json
│       └── example_04_research_reporting.json
│
├── pyproject.toml                       # exists — add `anthropic` only when LLM interpreter lands (§9.1)
├── Dockerfile                           # exists
└── README.md                            # exists
```

**Why this shape**

- **Routes mirror resources** (`system`, `diagrams`, `intent_graphs`), each a small module included by `api/router.py`. This keeps `router.py` an aggregator (and is the seam where a future `/v1` prefix attaches — §4.4).
- **Services mirror the two transformations**, not technical layers. `interpretation/` and `prompt_generation/` are the only two seams (§1.4). Each is a package with one public entry point exported from its `__init__.py`, so callers import `from app.services.prompt_generation import generate_prompt` and never reach into internals.
- **`interpretation/base.py` is the swap point.** An `IntentInterpreter` Protocol with one method (`interpret(diagram, description) -> InterpretationResult`) lets the deterministic implementation ship now and an LLM-backed one drop in later (§6.1) selected by config — no route or model change. This is the single concession to the "ambitious roadmap", and it is a one-method interface, not a plugin framework (`CLAUDE.md`).
- **`intent_graph_service.py` stays** (it exists today) but becomes a thin facade over `interpretation/`, so existing import paths and the file the scaffold already created keep working.
- **`db/` is quarantined and optional.** It is not imported by any route in the MVP. The artifact log (§8) is invoked, if at all, as a fire-and-forget write-through behind `settings.persistence_enabled` (default off). This honors "the MVP runs correctly with no database" (§1.6).
- **`tests/fixtures/` is shared truth.** The four examples from `docs/examples.md` become committed JSON fixtures used by backend tests AND handed to the frontend's `mockAdapter` (`frontend-plan.md` §7.2 wants "the exact example graphs/prompts from docs/examples.md"). One canonical copy prevents the mock and the real contract from drifting.

---

## 6. Intent Graph Service Design

This is the `diagram + description -> IntentGraphV0` seam. It is the riskiest part of the product (`CLAUDE.md`: "preserve meaning from user intent") and the one place where an LLM may eventually live. The design isolates that risk behind an interface and ships a deterministic default so the loop works end-to-end with no model, no key, and no network in CI.

### 6.1 The interpreter interface (`services/interpretation/base.py`)

```text
InterpretationResult                     # what every interpreter returns
  graph: IntentGraphV0
  warnings: list[str]                    # non-blocking notes surfaced to the client

IntentInterpreter (Protocol)
  interpret(diagram: DiagramPayload, description: str) -> InterpretationResult
```

- A **Protocol** (structural interface), not an ABC base class to inherit — keeps implementations decoupled and trivially mockable in tests.
- `get_interpreter()` factory in `services/interpretation/__init__.py` returns the implementation chosen by `settings.interpreter_mode` (`"deterministic"` default | `"llm"` future). The route handler depends on the factory via FastAPI dependency injection, so swapping the interpreter is a config change, never a code change at the call site.

### 6.2 The deterministic interpreter (`services/interpretation/deterministic.py`) — the MVP default

A rule-based mapper from diagram structure + light description parsing to `IntentGraphV0`. It is **not** trying to be clever; it is trying to be explainable, testable, and good enough to exercise the full loop and serve as the fixture generator. Its mapping rules, each traceable to the examples:

| Diagram / description signal                                  | → IntentGraphV0 field                          | Evidence |
|---------------------------------------------------------------|------------------------------------------------|----------|
| Each `step` node                                              | an `Actor` (name from label) + `source_ref` to node id | examples 1–4 |
| Linear edge `A → B` between steps                             | a `Dependency { from: A, to: B }`              | example 1 |
| A `decision` node with labeled out-edges                      | one `RoutingRule { condition: edge.label, target: edge.target-node-label }` per branch | example 2 |
| A `human` node                                                | a `HumanCheckpoint { stage: label }` + a "Human Approver" actor | example 3 |
| Ordered traversal of all nodes                                | `workflow_steps` (node labels in topological/visual order) | example 3 |
| First sentence / imperative of the description                | `goal` (title-cased noun phrase)               | all examples |
| Description phrases like "daily", "every day", "scheduled"    | `schedule`                                     | example 1 |
| Description numeric/threshold phrases ("exceed 10%")          | a `rules` entry (normalized, e.g. `price_change > 10%`) | example 1 |
| Description priority phrases ("urgent", "higher priority")    | a `constraints` entry (e.g. `urgent_requests_prioritized`) | example 2 |
| Description output phrases ("executive summary", "report")    | `output { type }`                              | example 4 |

- **Description parsing is keyword/heuristic, not NLP-heavy.** It uses a small, documented keyword table (schedule terms, priority terms, output terms) plus simple sentence extraction for `goal`. This is deliberately modest — `CLAUDE.md` warns against building infrastructure before proving the core; the deterministic interpreter exists to *prove the contract and the loop*, and to be replaced.
- **It populates `source_refs` wherever the mapping is structural** (actors ← nodes, routing ← edges), giving the frontend real traceability data to render against from day one (`frontend-plan.md` §6.1).
- **It is pure and synchronous** — no I/O, so it is fully unit-testable against `tests/fixtures/`. The acceptance bar: feeding each example's diagram+description produces a graph that is *equal to or a documented superset of* that example's `Expected Intent Graph` JSON. Where the deterministic mapper cannot infer a field the example shows (e.g. `responsibility` text), the test asserts structural equality on the inferable subset and records the gap as a known limitation, not a failure.

### 6.3 Graph validation (`services/interpretation/validation.py`)

The cross-field rules that the bare Pydantic model (§3.2) cannot express. Used in two places: as a post-step inside interpretation (to populate `warnings`), and on entry to `generate-prompt` (to reject incoherent graphs with `409 intent_graph_invalid`). This is the "Define validation rules" TODO from `docs/intent-graph.md`.

Two severities:

**Blocking (→ `409` on `generate-prompt`; an interpreter that produces these is a bug):**
- `goal` is non-empty after trim.
- At least one of {`actors`, `workflow_steps`} is non-empty (a graph with no participants and no steps cannot generate a meaningful prompt).
- Every `RoutingRule.target` resolves to a known `Actor.name` **or** a `workflow_steps` entry.
- Every `Dependency.from`/`to` resolves to a known `Actor.name` **or** a `workflow_steps` entry.

**Advisory (→ `warnings[]`, never blocks):**
- A `DiagramEdge.source`/`target` referenced no known node during interpretation (dangling edge dropped).
- `human_checkpoints` references a `stage` not present in `workflow_steps`.
- Duplicate actor names.
- `rules`/`constraints` entries that look like free text the generator will pass through verbatim (informational).

Validation returns a structured result (`{ blocking: [...], advisory: [...] }`); the route layer maps blocking → `ApiError(code="intent_graph_invalid", details=blocking)` and advisory → `response.warnings`.

### 6.4 The LLM-backed interpreter (future — designed, not built)

Reserved so the interface in §6.1 is the right shape now. When scheduled:

- A `LlmInterpreter` implements the same `IntentInterpreter` Protocol; selected by `settings.interpreter_mode="llm"`.
- It uses the latest Claude model (per environment guidance, default to the most capable current model; `anthropic` SDK added to `pyproject.toml` only at that point — `CLAUDE.md`: no deps without near-term purpose). Prompt-cache the system/instruction prefix; the per-request diagram+description is the only uncached suffix.
- The extraction prompt is the one stubbed in `prompts/intent-graph-extraction.md`; its output is parsed and **validated through the exact same §3.2 model and §6.3 rules** before returning. A parse/validation failure maps to `502 interpretation_failed` (§4.3). The deterministic interpreter can serve as a fallback.
- **PHI/secret guardrail (org instruction):** before any model call is built, the design must add input scrubbing/PII handling and follow the athenahealth PHI guidance (`http://go/claude-phi-guidelines`). Diagrams/descriptions are user business content and must not be assumed safe to send to an external model without that review. This is called out as a **hard prerequisite** on the `llm` mode, recorded here so it is not forgotten when the seam is activated.

This subsection is documentation of intent only; nothing in §6.4 is part of the MVP build.

---

## 7. Prompt Generation Service Design

This is the `IntentGraphV0 -> WorkflowPrompt` seam. Unlike interpretation, it is **fully deterministic and rule-based in the MVP and stays that way** — there is no LLM here. Generating the prompt from the graph by fixed rules is exactly what makes prompts "specific, structured, and explainable" and lets "each prompt section be traced back to graph elements" (`docs/mvp.md` Phase 2 success criteria). An LLM that rewrote the prompt would break traceability and testability.

### 7.1 Strategy: section builders compose the prompt

`generator.py` runs an ordered list of pure **section builders** (`sections.py`), each a function `IntentGraphV0 -> PromptSection | None` that returns `None` when its source data is absent. The generator concatenates the non-null sections' `body` into `WorkflowPrompt.text` and keeps the `PromptSection[]` list for the structured/traceable response (§3.3). This is the backend realization of the "Planned Sections" list in `prompts/workflow-prompt-generation.md`.

Ordered section builders and their graph sources (each carries `source_refs` back to the elements it consumed):

| Order | Section title (illustrative)     | Built from                          | Emitted when            |
|-------|----------------------------------|-------------------------------------|-------------------------|
| 1     | Objective                        | `goal` (+ `schedule` if present)    | always (goal required)  |
| 2     | Roles and Responsibilities       | `actors[]` (name + responsibility)  | `actors` non-empty      |
| 3     | Execution Order                  | `dependencies[]` or `workflow_steps`| either present          |
| 4     | Routing Rules                    | `routing_rules[]`                   | non-empty               |
| 5     | Business Rules                   | `rules[]`                           | non-empty               |
| 6     | Constraints                      | `constraints[]`                     | non-empty               |
| 7     | Human Review Checkpoints         | `human_checkpoints[]`               | non-empty               |
| 8     | Output Requirements              | `output`                            | present                 |

- **Section presence is driven by graph content**, mirroring the section-driven frontend renderer (`frontend-plan.md` §6.1). The four examples produce four differently-shaped prompts from one generator — exactly matching the four distinct `Expected Prompt` blocks in `docs/examples.md`.
- **`text` is assembled from `sections`, never independently**, so the copyable prompt and the structured breakdown can never disagree (§3.3).
- Builders live one-per-file-section in `sections.py` so each is independently unit-testable and the ordered list in `generator.py` reads as a table of contents.

### 7.2 Traceability by construction

Because each builder knows which graph elements it read, it attaches `source_refs` to its `PromptSection`. The "Roles" section references the actors (and, transitively via `Actor.source_ref`, the diagram nodes); the "Routing Rules" section references the routing rules (and their originating edges). This gives the frontend prompt-section-to-graph-element anchoring (`frontend-plan.md` §6.3, open question #3) with zero extra inference — it falls out of the builder structure.

### 7.3 Determinism and the test bar

- **Same graph in → byte-identical prompt out.** No timestamps, no randomness, stable ordering. This is what lets prompts be fixture-tested.
- **Acceptance bar:** feeding each of the four `Expected Intent Graph` JSONs from `docs/examples.md` produces text that matches that example's `Expected Prompt` up to whitespace/normalization. The example prompts in `docs/examples.md` are the golden files (stored under `tests/fixtures/`); `test_prompt_generation.py` asserts against them. Where the prose in an example prompt is richer than a deterministic template can produce verbatim (e.g. "Validate findings against trusted sources" vs. a templated "Validate findings"), the test asserts section presence, ordering, and key tokens rather than exact prose, and the gap is recorded — the same pragmatic bar as §6.2.
- **Templating mechanism:** plain Python string composition / `str.join` over the section list. No Jinja or template engine — the structure is small and code-shaped, and `prompts/` templates are for the *LLM extraction* step, not for this deterministic assembler. (Recorded so no one adds a template dependency here.)

### 7.4 Why no LLM in generation (explicit non-decision)

Listed so it is not revisited casually: generation stays deterministic because traceability, testability, determinism, and explainability are all stated MVP success criteria and an LLM rewrite forfeits all four. If a later phase wants "polished" prose, that is a *post-processing* step layered on top of (not replacing) the deterministic, traceable prompt — and it would be scheduled, not assumed.

---

## 8. Database Schema

### 8.1 Position: optional, off the request path, behind a flag

`docs/architecture.md` says explicitly: "Define tables after the Intent Graph schema stabilizes," and `database/README.md` says "The database should stay minimal until the MVP clarifies what must be persisted." The MVP's two operations are **stateless and need no database to function** (§2). Postgres is already wired in `docker-compose.yml`, but nothing in the request path may depend on it for the MVP.

Therefore the schema below is an **optional write-through artifact log**, not application state:

- Controlled by `settings.persistence_enabled` (default **off**). With it off, the `db/` package is never imported and the app has zero database dependency — tests, local dev, and the demo loop all run without Postgres.
- When on, each successful interpretation/generation is recorded as a fire-and-forget audit row **after** the response is built, so a database hiccup degrades to "not logged", never to a failed request (the write is wrapped and its failure only logs a warning).
- Purpose is **learning, not serving**: it captures real diagrams/descriptions/graphs/prompts so the team can "learn from real workflow examples" (`docs/mvp.md` core questions) and later refine `IntentGraphV0`. It is not read back by any MVP endpoint.

### 8.2 Tables (first real migration — replaces `0001_placeholder.sql`)

Minimal, append-only, JSONB-backed so the schema does not have to track every `IntentGraphV0` field change (the graph stores as a document; only a few columns are promoted for querying). This is the `0001`/first-schema TODO in `database/README.md` and `database/migrations/0001_placeholder.sql`.

```text
TABLE interpretation_runs
  id              uuid          PK, default gen_random_uuid()
  created_at      timestamptz   not null, default now()
  graph_version   text          not null     -- IntentGraphV0.version, promoted for filtering
  goal            text          not null     -- promoted from graph for quick scanning
  diagram         jsonb         not null     -- the submitted DiagramPayload
  description     text          not null     -- the submitted description
  intent_graph    jsonb         not null     -- the produced IntentGraphV0
  warnings        jsonb         not null, default '[]'
  interpreter     text          not null     -- "deterministic" | "llm" (provenance)

TABLE prompt_runs
  id                    uuid        PK, default gen_random_uuid()
  created_at            timestamptz not null, default now()
  graph_version         text        not null
  goal                  text        not null
  intent_graph          jsonb       not null   -- the input graph (may be human-edited)
  prompt_text           text        not null   -- WorkflowPrompt.text
  prompt_sections       jsonb       not null    -- WorkflowPrompt.sections
  interpretation_run_id uuid        null         -- soft link IF the graph came straight from a run; nullable because generate-prompt is stateless and the graph may be client-edited
```

Design notes:

- **Two append-only tables, no foreign-key-enforced graph table.** The interpret and generate operations are independent and stateless (§2); forcing a normalized `intent_graphs` table with FKs would impose a session/ownership model the MVP explicitly does not have. `prompt_runs.interpretation_run_id` is a *nullable soft link*, populated only if a client passes back a run id (a future convenience), never required.
- **JSONB for the documents, a few promoted columns** (`goal`, `graph_version`, `interpreter`, `created_at`) for the only queries we anticipate ("show me recent runs", "filter by schema version"). No heavy normalization — `CLAUDE.md`: "a heavily normalized database ... can slow down the search for the right Intent Graph model."
- **No `users`, `orgs`, `projects`, `versions`, `exports`, or runtime-state tables.** Every one of those is a later-phase concern (`database/README.md` "Planned Areas") and is a TODO, not a table.
- **Migration tooling:** the existing convention is raw SQL files run by Postgres' `docker-entrypoint-initdb.d` (see `docker-compose.yml`). The MVP keeps that — `0002_artifact_log.sql` adds these tables. A real migration tool (Alembic) is the documented trigger-on-need, deferred until persistence is on the request path or schema churn demands it (`database/README.md` "Add migration tooling" TODO).
- **Access layer:** `db/artifacts.py` exposes two functions (`record_interpretation_run`, `record_prompt_run`) using `psycopg` (already a dependency) with a lazily-created connection from `db/engine.py`. No ORM (`backend/README.md`: "Add database access layer only after persistence requirements are clear" — this is the minimum that clears it). The functions accept the already-built Pydantic models and serialize to JSONB.

### 8.3 Data-handling guardrail

Per the org instruction, persisted diagrams/descriptions are user business content and **must not contain PHI/PII/secrets**; examples and fixtures use only synthetic/anonymized data (as the four in `docs/examples.md` already are). When `persistence_enabled` is turned on in any shared environment, retention/anonymization assumptions must be documented first (`database/README.md` "Document backup and data retention assumptions before production" TODO). Recorded as a precondition on enabling the flag.

---

## 9. Cross-Cutting Concerns

### 9.1 Configuration (`core/config.py`, expand)

The existing `Settings` has only `database_url`. Add MVP-relevant settings, all env-overridable (the scaffold already uses `pydantic-settings` with `.env`):

```text
Settings
  app_name: str = "Intent-to-Agent-Orchestration API"
  environment: str = "local"             # local | dev | prod  (drives docs exposure, log format)
  database_url: str = <existing default>
  interpreter_mode: str = "deterministic"  # deterministic | llm  (selects §6.1 implementation)
  persistence_enabled: bool = False        # gates the §8 artifact log; off by default
  cors_allow_origins: list[str] = ["http://localhost:3000"]   # the Next.js dev origin
  # FUTURE (not read in MVP, documented so the shape is known):
  # anthropic_api_key: str | None = None   # only when interpreter_mode="llm"
  # log_level: str = "INFO"
```

- Defaults make the **deterministic, no-database, CORS-to-localhost** configuration the zero-config local default — `docker compose up` works with no `.env` edits.
- `anthropic_api_key` is listed but commented as future so the secret's shape is anticipated without inviting it into the MVP (it would be sourced from env/secret store, never committed — org guardrail).

### 9.2 Error handling (`core/errors.py` + handlers in `main.py`)

- An `AppError` base exception carries `(code, message, http_status, details)`; concrete subclasses map to the §4.3 codes (`DiagramInvalidError`, `IntentGraphInvalidError`, `InterpretationFailedError`, etc.). Services raise these; they never raise bare `HTTPException`, keeping services framework-light and testable.
- **Three exception handlers** registered in `create_app()`:
  1. `AppError` → serialize to `ApiErrorResponse` with its `http_status`.
  2. `RequestValidationError` (FastAPI) → repackage as `ApiErrorResponse(code="validation_error", http=422, details=<pydantic errors>)` so even framework validation matches the one error envelope the frontend expects.
  3. `Exception` (catch-all) → log with stack, return `ApiErrorResponse(code="internal_error", http=500)` with **no internals** in the body (org guardrail: no leaking).
- Net effect: **every** non-2xx response, from any source, is an `ApiErrorResponse` — the single shape `frontend-plan.md` §6.4 / §7.5 codes against.

### 9.3 Logging (`core/logging.py`)

- Structured logging (JSON in `prod`, human-readable in `local`), configured once at app startup. Each request logged with method, path, status, duration; each interpretation/generation logged with `interpreter`, `graph_version`, counts (n_nodes, n_actors), and `warnings` count — **never** the raw diagram/description/graph content (PHI/secret guardrail; content goes only to the opt-in artifact log §8, not to logs).
- No external log shipping, no tracing/OpenTelemetry, no metrics backend in the MVP — those are observability concerns explicitly deferred to the execution-runtime phase (`docs/mvp.md` Phase 5, `docs/architecture.md`). Recorded as TODO.

### 9.4 CORS & health

- `CORSMiddleware` allowing `settings.cors_allow_origins` (localhost:3000 default) so the browser frontend can call the API directly — the frontend plan makes all calls client-side with no BFF (`frontend-plan.md` §7.4), which requires CORS on the backend. This is the one piece of `main.py` wiring the current scaffold lacks for the frontend to actually connect.
- `GET /health` stays dependency-free (returns `{status: "ok"}`) in the MVP. A `GET /health/ready` that checks Postgres is reserved for **when persistence is on the request path** — which it is not (§8). Documented, not built.

### 9.5 Testing strategy

Mirrors `backend/README.md` "Add integration tests once the first MVP endpoint is defined" and the existing `tests/test_health.py` pattern (`TestClient`).

- **Model tests** (`test_models.py`): every example JSON in `tests/fixtures/` round-trips through `IntentGraphV0` (parse → dump → parse) unchanged; `extra="forbid"` rejects an unknown request key; `Dependency` serializes `from_` as `"from"`.
- **Service tests** (`test_interpretation.py`, `test_validation.py`, `test_prompt_generation.py`): pure, no `TestClient`, no network, no DB. The acceptance bars in §6.2 and §7.3, plus each validation rule in §6.3.
- **API contract tests** (`test_api_interpret.py`, `test_api_generate_prompt.py`): `TestClient` happy path for each endpoint against the fixtures; plus the error matrix — empty diagram → `422 validation_error`, incoherent graph → `409 intent_graph_invalid`, malformed body → `422` — asserting the `ApiErrorResponse` shape and `code` each time.
- **No DB in the default test run.** `persistence_enabled=False` for tests; the artifact-log functions get their own focused test (skipped unless a test Postgres is available) so CI stays network-free.
- **Tooling already present:** `pytest`, `httpx`, `ruff`, `mypy` are in `pyproject.toml` dev deps. The plan adds no test dependency. `ruff`/`mypy` clean is part of done (the `pyproject.toml` TODO to tighten lint/type settings is picked up here).

---

## 10. Implementation Sequencing (for when code begins)

Thin vertical slices mirroring `docs/mvp.md`'s incremental strategy and dovetailing with the frontend slices (`frontend-plan.md` §9). Each slice is independently testable; the loop is demoable from slice 4 onward.

1. **Contracts (models).** Write `app/models/{diagram,intent_graph,prompt,api}.py` per §3; capture the four examples as `tests/fixtures/*.json`. Prove via `test_models.py` (round-trip + examples validate). No routes yet. — *This is the deliverable the frontend's open questions (§11) are blocked on; it unblocks the live flip.*
2. **Prompt generation.** `services/prompt_generation/*` per §7 + `test_prompt_generation.py` against the example prompts. (Done before interpretation because it is pure, deterministic, and validates the graph→prompt half independently.)
3. **Validation + deterministic interpreter.** `services/interpretation/*` per §6.2–6.3 + tests. Now `diagram+description → graph → prompt` works in pure Python.
4. **API surface.** `app/api/routes/*`, expand `router.py`, wire exception handlers + CORS in `main.py` (§9). `test_api_*`. **The full HTTP loop is live on the deterministic interpreter** — the frontend can flip `NEXT_PUBLIC_API_MODE=live` (`frontend-plan.md` §9 slice 6).
5. **Optional artifact log.** `db/*` + `0002_artifact_log.sql` per §8, behind the flag, fire-and-forget. Default stays off; the loop is unaffected.
6. **(Future, scheduled) LLM interpreter.** `services/interpretation/deterministic.py` → add `LlmInterpreter` sibling per §6.4, gated by `interpreter_mode="llm"`, **after** the PHI prerequisite is satisfied. Not part of MVP.

Slices 1–4 are the MVP backend. Slice 5 is optional. Slice 6 is explicitly later.

---

## 11. Open Questions Resolved + Remaining Decisions

### 11.1 Answers to `frontend-plan.md` §11

The frontend listed five questions blocking its live flip. This design answers all five:

1. **`IntentGraphV0` — required vs optional fields, canonical key names.** Defined in §3.2. Only `goal` is required; all collections default `[]`, all scalars `None`. Canonical keys are the snake_case union of the four examples (`actors`, `dependencies`, `rules`, `routing_rules`, `constraints`, `human_checkpoints`, `workflow_steps`, `output`, `schedule`) plus `version`, `source_refs`, `extra`.
2. **Field casing.** **snake_case on the wire** (§2, §3). The frontend's `http.ts` maps to camelCase; the backend stays idiomatic. The only keyword exception is `Dependency.from_` → serialized as `"from"` (§3.2).
3. **Traceability / `sourceRefs`.** **Yes, reserved and partially populated.** `IntentGraphV0.source_refs` and `PromptSection.source_refs` exist from day one (§3.2, §3.3). The deterministic interpreter fills structural refs (actor←node, routing←edge, §6.2) and the prompt generator fills section refs by construction (§7.2). Empty where untraceable; never required.
4. **Endpoint paths/verbs.** **Confirmed as proposed:** `POST /diagrams:interpret`, `POST /intent-graphs:generate-prompt`, `GET /health` (§4.1).
5. **Prompt response shape.** **Both `text` and structured `sections`** (§3.3). The deterministic generator always emits both; the frontend may render `text` only or use `sections` for anchoring.

### 11.2 Decisions this plan makes (and the trade-off accepted)

- **Stateless endpoints, no server-side graph store** for the MVP — accepted trade-off: `generate-prompt` cannot trust the graph's provenance and must re-validate (§2, §6.3). Worth it: no premature session/ownership model.
- **Deterministic interpreter as the default**, LLM behind a flagged seam — accepted trade-off: the MVP's graphs are heuristic, not "smart" (§6.2). Worth it: the entire loop is testable, network-free, and demoable now, and proves the *contract* the smart version will fill.
- **Persistence off the request path, behind a flag** — accepted trade-off: no durable history by default (§8). Worth it: zero infra coupling for the core hypothesis.
- **No `/v1` URL prefix, schema-versioned instead** (§4.4); **no ORM/Alembic/Celery/broker** (§1.8, §8.2) — all deferred with recorded triggers.

### 11.3 Remaining decisions to confirm with stakeholders

- **`workflow_steps` ordering source.** The deterministic interpreter derives order from edge traversal; when a diagram is disconnected or cyclic, the fallback ordering (visual/top-down vs insertion) needs a decision (§6.2). Low stakes for the four examples (all linear); flagged for multi-branch examples (`docs/examples.md` Future TODO).
- **Whether `interpretation_run_id` linkage is worth exposing** to the client (to connect a prompt back to its run) once persistence is on — currently a nullable soft link only (§8.2).
- **PHI review sign-off** is a hard gate before `interpreter_mode="llm"` or `persistence_enabled=true` in any shared environment (§6.4, §8.3) — owner and process to be named.

---

## 12. Explicitly Out Of Scope (TODO markers only)

Carried here so the structure is not rebuilt later, but **none are implemented in the MVP** (consistent with `CLAUDE.md`, `docs/mvp.md` phases 3–5):

- Workflow JSON generation + schema (Phase 3) → future `app/models/workflow.py`, `app/services/workflow_json/`.
- Framework exporters — LangGraph, CrewAI, AutoGen, Langflow, Flowise (Phase 4) → future `app/services/exporters/<target>/`, each an adapter consuming workflow JSON, never the Intent Graph directly.
- Execution runtime, run state, traces, approvals (Phase 5) → future `app/services/runtime/`, plus the deferred DB tables.
- LLM-backed interpretation (§6.4) — designed, flag-gated, PHI-prerequisite, not built.
- Auth, organizations, billing, team management, marketplace.
- Server-side diagram/graph persistence as application state (vs. the opt-in audit log), versioned graph history, project/workspace entities.
- API URL versioning (`/v1`), Alembic migrations, observability/metrics/tracing backends, rate limiting, background jobs/queues, message bus.
- A `GET /health/ready` deep dependency probe (until persistence is on the request path).

---

## TODO

- Confirm §11.3 remaining decisions with the product/backend owner.
- Produce `app/models/*.py` from §3 once this plan is accepted (unblocks the frontend live flip).
- Capture the four `docs/examples.md` workflows as `backend/tests/fixtures/*.json` (shared with the frontend mock per `frontend-plan.md` §7.2).
- Replace `IntentGraphPlaceholder` (model + frontend `types/intent.ts`) with `IntentGraphV0` and keep the two in sync.
- Replace `database/migrations/0001_placeholder.sql` planning with the real `0002_artifact_log.sql` only when persistence is enabled.
- Revisit the interpreter-mode, persistence, and versioning deferrals only when a recorded trigger condition is hit.
