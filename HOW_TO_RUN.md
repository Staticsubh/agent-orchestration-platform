# How to Run and Use the Platform

This guide covers running the **Intent-to-Agent-Orchestration Platform** locally and
walking through its core loop end to end.

## What this app does (MVP boundary)

The platform turns a business workflow you describe — as a small diagram plus a
plain-language description — into a structured, explainable representation and a
ready-to-use workflow prompt. The MVP is intentionally one transformation:

```text
Diagram + Description
  ->  Intent Graph        (the semantic source of truth)
  ->  Workflow Prompt     (a copyable, section-by-section prompt)
```

It is **not** a visual node editor for wiring agents together. The value is the
semantic step in the middle: the **Intent Graph**. Everything downstream is
generated from it.

Two things worth knowing before you start:

- The backend interpreter runs in a **deterministic, network-free** mode by
  default (`interpreter_mode=deterministic`). The full loop works with **no
  model, no API key, and no database**.
- The frontend defaults to **mock mode** and does not call the backend until you
  explicitly switch it to live mode (see [Frontend quickstart](#frontend-quickstart)).

Workflow JSON, framework exporters (LangGraph, CrewAI, Langflow, etc.),
execution runtime, authentication, and durable persistence are **not**
implemented yet — they are deferred by design.

---

## Prerequisites

| Tool       | Version          | Needed for                          |
|------------|------------------|-------------------------------------|
| Python     | >= 3.12          | Backend (`backend/pyproject.toml`)  |
| Node.js    | 18+ (Next.js 15) | Frontend                            |
| npm        | bundled with Node| Frontend dependencies               |
| Docker     | optional         | One-command full stack              |

> `frontend/package.json` does not pin an `engines` field. Next.js 15 / React 19
> require a current Node LTS (Node 18 or newer; Node 20+ recommended).

---

## Backend quickstart

All commands below run from the `backend/` directory.

### 1. Create a virtual environment and install

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

This installs the runtime dependencies plus the dev tools (`pytest`, `httpx`,
`ruff`, `mypy`).

### 2. Run the dev server

```bash
uvicorn app.main:app --reload
```

The API is now at `http://localhost:8000`.

- Interactive docs (Swagger UI): **http://localhost:8000/docs**
- Raw OpenAPI schema: **http://localhost:8000/openapi.json**

No `.env` file is required — the defaults run the deterministic interpreter with
no database and allow CORS from the Next.js dev origin (`http://localhost:3000`).

### 3. Quality checks

```bash
ruff check app tests   # lint
mypy app               # type-check (strict)
pytest                 # tests (models, services, API contract)
```

---

## Frontend quickstart

All commands below run from the `frontend/` directory.

### 1. Install and run

```bash
cd frontend
npm install
npm run dev
```

The app is now at **http://localhost:3000**.

Other scripts (from `frontend/package.json`): `npm run build`, `npm run start`,
`npm run lint`, `npm run typecheck`.

### 2. Point the frontend at the live backend

By default the frontend runs in **mock mode** and serves built-in fixtures — it
never calls the backend. To make it talk to your running FastAPI server, set two
environment variables (read by `frontend/src/lib/api/endpoints.ts` and
`frontend/src/lib/api/http.ts`):

```bash
NEXT_PUBLIC_API_MODE=live
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Put them in `frontend/.env.local` so Next.js picks them up:

```bash
# frontend/.env.local
NEXT_PUBLIC_API_MODE=live
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Then restart `npm run dev`. Notes:

- `NEXT_PUBLIC_API_MODE` must be exactly `live` to leave mock mode; any other
  value (or unset) keeps it in mock mode.
- `NEXT_PUBLIC_API_BASE_URL` defaults to `http://localhost:8000` even in live
  mode, so you only strictly need to set it if your backend runs elsewhere.
- Make sure the backend is running first (see above); the backend already allows
  CORS from `http://localhost:3000`.

---

## Docker option

From the repository root:

```bash
docker compose up --build
```

Per `docker-compose.yml`, this starts three containers:

| Service    | Container                          | Port  | Notes                                              |
|------------|------------------------------------|-------|----------------------------------------------------|
| `postgres` | `agent-orchestration-postgres`     | 5432  | Postgres 16; has a healthcheck. Not on the request path in the MVP. |
| `backend`  | `agent-orchestration-backend`      | 8000  | FastAPI; waits for Postgres to be healthy.         |
| `frontend` | `agent-orchestration-frontend`     | 3000  | Next.js; depends on the backend.                   |

After it comes up: backend at `http://localhost:8000` (docs at `/docs`),
frontend at `http://localhost:3000`. No `.env` edits are required for the
defaults; the Postgres credentials in the compose file are local-only
placeholders.

> Postgres is included for forthcoming optional persistence; the MVP request
> path (interpret -> generate prompt) does not depend on it.

---

## How to use the app

The backend exposes exactly **three** endpoints. The wire format is JSON in
`snake_case`. (One field uses the key `"from"` / `"to"` because `from` is a
Python keyword.)

| Method | Path                              | Purpose                                  |
|--------|-----------------------------------|------------------------------------------|
| GET    | `/health`                         | Liveness probe; returns `{"status":"ok"}`|
| POST   | `/diagrams:interpret`             | Diagram + description -> Intent Graph    |
| POST   | `/intent-graphs:generate-prompt`  | Intent Graph -> Workflow Prompt          |

The worked example below uses a **competitor-monitoring** workflow and shows the
full loop with `curl`. Start the backend first (`uvicorn app.main:app --reload`).

### Step 0 — Health check

```bash
curl -s http://localhost:8000/health
```

```json
{ "status": "ok" }
```

### Step 1 — Interpret a diagram + description into an Intent Graph

`POST /diagrams:interpret` takes a `diagram` (nodes + edges) and a `description`.
A node's `kind` is one of `step`, `decision`, or `human`. The interpreter maps
`step` nodes to actors, linear edges to dependencies, and parses light cues from
the description (here: `daily` -> a schedule, `exceed 10%` -> a business rule).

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

Response (`InterpretDiagramResponse` — an `intent_graph` plus non-blocking
`warnings`):

```json
{
  "intent_graph": {
    "version": "v0",
    "goal": "Competitor Pricing",
    "actors": [
      { "name": "Research Agent",     "responsibility": "Collect competitor pricing", "source_ref": "n1" },
      { "name": "Validation Agent",   "responsibility": "Validate extracted pricing", "source_ref": "n2" },
      { "name": "Notification Agent", "responsibility": "Notify sales team",          "source_ref": "n3" }
    ],
    "dependencies": [
      { "from": "Research Agent",   "to": "Validation Agent" },
      { "from": "Validation Agent", "to": "Notification Agent" }
    ],
    "rules": ["price_change > 10%"],
    "routing_rules": [],
    "constraints": [],
    "human_checkpoints": [],
    "workflow_steps": ["Research", "Validation", "Notification"],
    "output": null,
    "schedule": "daily",
    "source_refs": [
      { "element": "Research Agent",                      "diagram_node_id": "n1", "diagram_edge_id": null },
      { "element": "Validation Agent",                    "diagram_node_id": "n2", "diagram_edge_id": null },
      { "element": "Notification Agent",                  "diagram_node_id": "n3", "diagram_edge_id": null },
      { "element": "Research Agent->Validation Agent",    "diagram_node_id": null, "diagram_edge_id": "e1" },
      { "element": "Validation Agent->Notification Agent","diagram_node_id": null, "diagram_edge_id": "e2" }
    ],
    "extra": {}
  },
  "warnings": []
}
```

Every collection field has a default, so a graph carrying only `goal` is valid;
empty sections are simply omitted from the generated prompt later. `source_refs`
trace each graph element back to the diagram node/edge it came from.

### Step 2 — Generate a workflow prompt from that Intent Graph

Take the `intent_graph` object returned in Step 1 and send it as the
`intent_graph` field of `POST /intent-graphs:generate-prompt`. The graph is
re-validated on entry (it may have been edited on the client in between):

```bash
curl -s -X POST http://localhost:8000/intent-graphs:generate-prompt \
  -H "Content-Type: application/json" \
  -d '{
    "intent_graph": {
      "version": "v0",
      "goal": "Competitor Pricing",
      "actors": [
        { "name": "Research Agent",     "responsibility": "Collect competitor pricing" },
        { "name": "Validation Agent",   "responsibility": "Validate extracted pricing" },
        { "name": "Notification Agent", "responsibility": "Notify sales team" }
      ],
      "dependencies": [
        { "from": "Research Agent",   "to": "Validation Agent" },
        { "from": "Validation Agent", "to": "Notification Agent" }
      ],
      "rules": ["price_change > 10%"],
      "schedule": "daily"
    }
  }'
```

Response (`GeneratePromptResponse` — a `prompt` with a flat `text` plus a
structured `sections` breakdown, and any advisory `warnings`):

```json
{
  "prompt": {
    "text": "Objective\nCreate a workflow for: Competitor Pricing. Run daily.\n\nRoles and Responsibilities\nResearch Agent:\n- Collect competitor pricing.\n\nValidation Agent:\n- Validate extracted pricing.\n\nNotification Agent:\n- Notify sales team.\n\nExecution Order\nResearch Agent → Validation Agent\nValidation Agent → Notification Agent\n\nBusiness Rules\n- price_change > 10%",
    "sections": [
      { "title": "Objective",                  "body": "Create a workflow for: Competitor Pricing. Run daily.",                                            "source_refs": [ { "element": "goal", "diagram_node_id": null, "diagram_edge_id": null } ] },
      { "title": "Roles and Responsibilities",  "body": "Research Agent:\n- Collect competitor pricing.\n\nValidation Agent:\n- Validate extracted pricing.\n\nNotification Agent:\n- Notify sales team.", "source_refs": [ /* one ref per actor */ ] },
      { "title": "Execution Order",             "body": "Research Agent → Validation Agent\nValidation Agent → Notification Agent",                "source_refs": [ /* one ref per dependency */ ] },
      { "title": "Business Rules",              "body": "- price_change > 10%",                                                                            "source_refs": [ { "element": "price_change > 10%", "diagram_node_id": null, "diagram_edge_id": null } ] }
    ]
  },
  "warnings": []
}
```

The `prompt.text` field rendered (this is the copyable artifact):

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

That is the full loop: a diagram + description became an explainable Intent
Graph, and the Intent Graph deterministically produced a structured workflow
prompt. The same graph always yields the same prompt.

### Notes on responses and errors

- Section presence is driven by graph content. Add `routing_rules`,
  `constraints`, `human_checkpoints`, or an `output` to the graph and the
  corresponding sections (Routing Rules, Constraints, Human Review Checkpoints,
  Output Requirements) appear in the prompt.
- Every non-2xx response uses one error envelope:
  `{ "error": { "code": ..., "message": ..., "details": ... } }`.
  - A malformed body (missing field, unknown key, empty diagram/description) is
    `422` with `code: "validation_error"`.
  - A well-formed but semantically incoherent graph (e.g. a dependency that
    points at an actor that does not exist) is `409` with
    `code: "intent_graph_invalid"`, and the failing rules are listed in
    `details`.
