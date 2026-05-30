# Intent-to-Agent-Orchestration Platform

Turn a business workflow — described as a small **diagram plus a plain-language
description** — into a structured, explainable representation and a ready-to-use
**workflow prompt**.

This is not another visual node editor for wiring agents together (Langflow,
Flowise, and friends are future *export targets*, not what this is). The value is
the semantic step in the middle: understanding what a workflow *means*,
capturing it as an **Intent Graph**, and generating dependable orchestration
artifacts from that graph.

The project is intentionally **MVP-first**. The current, implemented slice is one
transformation:

```text
Diagram + Description
  ->  Intent Graph        (the semantic source of truth)
  ->  Workflow Prompt     (a copyable, section-by-section prompt)
```

> **Status:** the backend MVP for this loop is **implemented and tested** —
> `POST /diagrams:interpret` and `POST /intent-graphs:generate-prompt`, backed by
> typed `IntentGraphV0` contracts, a deterministic interpreter, a deterministic
> prompt generator, 67 tests, and `ruff` + `mypy --strict` clean. The frontend is
> a Next.js diagram workspace that runs against built-in fixtures by default and
> can be pointed at the live backend.

---

## Why it's built this way

The first durable artifact is the **Intent Graph**. If it is useful, stable, and
explainable, every downstream generator (prompt, then workflow JSON, then
framework exporters) becomes easier to build. So the codebase grows by proving
one semantic transformation at a time rather than building platform
infrastructure up front. A few principles that follow from that:

- **The Intent Graph is the semantic source of truth.** Diagrams are *input*, not
  the final representation.
- **Generated prompts are explainable from graph structure.** Each prompt section
  traces back to the graph elements (and diagram nodes/edges) it came from.
- **The core loop is deterministic and dependency-light.** The default
  interpreter is rule-based and runs with **no model, no API key, and no
  database**, so the whole loop is testable and demoable offline.
- **Future export targets are compiler targets, not schema influences.** Nothing
  in the Intent Graph assumes LangGraph, CrewAI, AutoGen, Langflow, or Flowise.

---

## Architecture at a glance

The target architecture is layered; only the first layers exist today.

```text
Frontend diagram workspace   (Next.js + React Flow)         ── implemented (mock + live modes)
        │
API boundary                 (FastAPI)                       ── implemented
        │
Intent interpretation        (diagram + description → graph)  ── implemented (deterministic)
        │
Intent Graph schema          (IntentGraphV0 + validation)     ── implemented
        │
Prompt generation            (graph → workflow prompt)        ── implemented (deterministic)
        │
Workflow JSON  →  Exporters  →  Execution runtime             ── designed, not built (deferred)
```

### Backend endpoints

JSON wire format is `snake_case`. (One field uses the key `"from"` / `"to"`
because `from` is a Python keyword.)

| Method | Path                              | Purpose                                   |
|--------|-----------------------------------|-------------------------------------------|
| GET    | `/health`                         | Liveness probe; returns `{"status":"ok"}` |
| POST   | `/diagrams:interpret`             | Diagram + description → Intent Graph      |
| POST   | `/intent-graphs:generate-prompt`  | Intent Graph → Workflow Prompt            |

Interactive API docs (Swagger UI) are served at `http://localhost:8000/docs` and
the raw schema at `/openapi.json` once the backend is running.

---

## Tech stack

- **Frontend:** Next.js, React, TypeScript, React Flow
- **Backend:** FastAPI, Pydantic v2, Python 3.12+
- **Database:** PostgreSQL (wired via Docker Compose; **off the request path** in
  the MVP — included for forthcoming optional persistence)
- **Future workflow targets:** LangGraph, CrewAI, AutoGen, Langflow, Flowise

---

## Repository layout

```text
agent-orchestration-platform/
├── README.md            # you are here
├── HOW_TO_RUN.md        # detailed run + usage guide (full worked example)
├── CLAUDE.md            # project context and guardrails for AI coding agents
├── docker-compose.yml   # postgres + backend + frontend
├── backend/             # FastAPI service (implemented MVP)
│   ├── app/
│   │   ├── api/         #   routers: system, diagrams, intent_graphs
│   │   ├── models/      #   Pydantic contracts incl. IntentGraphV0
│   │   ├── services/    #   interpretation/ and prompt_generation/ seams
│   │   └── core/        #   config, errors, logging
│   └── tests/           #   model, service, and API contract tests + fixtures
├── frontend/            # Next.js diagram workspace
├── database/            # migrations + seeds (minimal; deferred)
├── docs/                # mvp, architecture, intent-graph, backend/frontend plans
├── examples/            # canonical workflow examples
├── prompts/             # prompt templates (for the future LLM interpreter)
└── scripts/             # bootstrap helpers
```

---

## Quickstart

Full instructions (prerequisites, Docker, frontend live-mode wiring, and a
complete worked example) are in **[HOW_TO_RUN.md](./HOW_TO_RUN.md)**. The short
version:

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload          # http://localhost:8000/docs
```

No `.env` is required — the defaults run the deterministic interpreter with no
database and allow CORS from the Next.js dev origin (`http://localhost:3000`).

Quality checks:

```bash
ruff check app tests   # lint
mypy app               # type-check (strict)
pytest                 # 67 tests
```

### Frontend

```bash
cd frontend
npm install
npm run dev                            # http://localhost:3000
```

The frontend defaults to **mock mode** (built-in fixtures). To talk to the live
backend, create `frontend/.env.local`:

```bash
NEXT_PUBLIC_API_MODE=live
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

then restart `npm run dev`. (`NEXT_PUBLIC_API_MODE` must be exactly `live`.)

### Docker (full stack)

```bash
docker compose up --build
```

Starts Postgres (`:5432`), the backend (`:8000`), and the frontend (`:3000`). The
Postgres credentials in the compose file are local-only placeholders.

---

## Using the app — the loop in 2 calls

Start the backend, then interpret a diagram and turn the resulting graph into a
prompt. (See **[HOW_TO_RUN.md](./HOW_TO_RUN.md#how-to-use-the-app)** for the full
request/response bodies.)

**1. Interpret** a diagram + description into an Intent Graph:

```bash
curl -s -X POST http://localhost:8000/diagrams:interpret \
  -H "Content-Type: application/json" \
  -d '{
    "diagram": {
      "nodes": [
        { "id": "n1", "kind": "step", "label": "Research",     "notes": "Collect competitor pricing" },
        { "id": "n2", "kind": "step", "label": "Validation",   "notes": "Validate extracted pricing" },
        { "id": "n3", "kind": "step", "label": "Notification", "notes": "Notify sales team" }
      ],
      "edges": [
        { "id": "e1", "source": "n1", "target": "n2" },
        { "id": "e2", "source": "n2", "target": "n3" }
      ]
    },
    "description": "Monitor competitor pricing daily. Alert the sales team when prices exceed 10%."
  }'
```

This returns an `intent_graph` with three actors, two dependencies,
`rules: ["price_change > 10%"]`, `schedule: "daily"`, and `source_refs` tracing
each element back to its diagram node/edge.

**2. Generate a prompt** by sending that `intent_graph` back to the second
endpoint (it is re-validated on entry, since the client may have edited it):

```bash
curl -s -X POST http://localhost:8000/intent-graphs:generate-prompt \
  -H "Content-Type: application/json" \
  -d '{ "intent_graph": { /* the graph object returned by step 1 */ } }'
```

The response carries a copyable `prompt.text` plus a structured `prompt.sections`
breakdown. The rendered `text`:

```text
Objective
Create a workflow for: Competitor Pricing. Run daily.

Roles and Responsibilities
Research Agent:
- Collect competitor pricing.

Validation Agent:
- Validate extracted pricing.

Notification Agent:
- Notify sales team.

Execution Order
Research Agent → Validation Agent
Validation Agent → Notification Agent

Business Rules
- price_change > 10%
```

Section presence is driven by graph content — add `routing_rules`,
`constraints`, `human_checkpoints`, or an `output` and the corresponding sections
appear. The same graph always produces the same prompt.

**Errors** use one envelope, `{ "error": { "code", "message", "details" } }`: a
malformed body is `422 validation_error`; a well-formed but incoherent graph
(e.g. a dependency pointing at a nonexistent actor) is `409 intent_graph_invalid`
with the failing rules in `details`.

---

## Roadmap

1. **Phase 1 — Diagram → Intent Graph** ✅ *implemented (deterministic interpreter)*
2. **Phase 2 — Intent Graph → Prompt Generation** ✅ *implemented (deterministic generator)*
3. **Phase 3 — Intent Graph → Workflow JSON** — designed, not built
4. **Phase 4 — Workflow JSON → LangGraph / CrewAI exporters** — deferred
5. **Phase 5 — Execution Runtime** (state, observability, approvals) — deferred

Explicitly **out of scope** for the MVP and deferred with recorded triggers (see
`docs/backend-plan.md` §12): framework exporters, execution runtime, auth,
billing, durable application persistence, API URL versioning, and an LLM-backed
interpreter (designed and flag-gated behind a data-handling prerequisite).

See **`docs/mvp.md`** for sequencing and **`docs/architecture.md`** /
**`docs/backend-plan.md`** for the design.

---

## License

Licensed under the Apache License 2.0 — see [LICENSE](./LICENSE).
