# Backend

FastAPI service for the Intent-to-Agent-Orchestration Platform.

## Current Scope

The backend implements the MVP transformation defined in `../docs/mvp.md` and
designed in `../docs/backend-plan.md`:

```text
Diagram + Description  ->  Intent Graph  ->  Generated Workflow Prompt
```

Two stateless endpoints plus a health probe:

| Operation         | Method + path                          | Response                   |
|-------------------|----------------------------------------|----------------------------|
| Interpret diagram | `POST /diagrams:interpret`             | `InterpretDiagramResponse` |
| Generate prompt   | `POST /intent-graphs:generate-prompt`  | `GeneratePromptResponse`   |
| Health            | `GET /health`                          | `{ "status": "ok" }`       |

Interpretation uses a deterministic, network-free interpreter by default
(`interpreter_mode=deterministic`), so the full loop runs with no model, no API
key, and no database. The browsable contract is FastAPI's OpenAPI at `/docs` and
`/openapi.json`.

Workflow JSON, framework exporters, execution runtime, auth, and durable
persistence are intentionally NOT implemented (see `../docs/backend-plan.md`
§12). An LLM-backed interpreter is designed but flag-gated behind a PHI
prerequisite (§6.4); the optional artifact log (§8) is off by default.

## Module Map

- `app/main.py` — `create_app()`: routers, CORS, exception handlers, logging.
- `app/api/router.py` — aggregator; `app/api/routes/` — one module per resource.
- `app/models/` — Pydantic contracts: `diagram`, `intent_graph` (`IntentGraphV0`),
  `prompt`, `api` (request/response + error envelope).
- `app/services/interpretation/` — diagram + description -> graph (interface,
  deterministic implementation, cross-field validation).
- `app/services/prompt_generation/` — graph -> prompt (deterministic section
  builders).
- `app/core/` — `config`, `errors`, `logging`.
- `tests/` — model, service, and API contract tests; `tests/fixtures/` holds the
  four `../docs/examples.md` graphs as shared JSON.

## Running

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Dev server
uvicorn app.main:app --reload      # http://localhost:8000/docs

# Checks
ruff check app tests
mypy app
pytest
```

## TODO (deferred, with recorded triggers in `../docs/backend-plan.md`)

- Optional artifact log (`app/db/`, `0002_artifact_log.sql`) — only when
  `persistence_enabled` is turned on (§8).
- LLM-backed interpreter (`interpreter_mode=llm`) — only after the PHI review
  prerequisite is satisfied (§6.4).
- API URL versioning (`/v1`) — the seam is reserved in `app/api/router.py` (§4.4).
