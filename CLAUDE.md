# CLAUDE.md

This file gives AI coding agents project context, working constraints, and guardrails for the Intent-to-Agent-Orchestration Platform.

## Product Identity

This project is an Intent-to-Agent-Orchestration Platform. It helps users describe business workflows through diagrams and natural-language intent, then turns that semantic understanding into progressively richer orchestration artifacts.

This is not another visual node editor for manually wiring agents. Tools like Langflow and Flowise are important future export targets, but this product should sit one level above them. The core value is semantic interpretation: understanding the business workflow, extracting intent, and generating agent-ready structure.

## Current MVP Boundary

The current goal is intentionally narrow:

```text
Diagram + Description
-> Intent Graph
-> Generated Workflow Prompt
```

Do not build the final platform yet.

Do not implement agent execution, multi-agent runtime orchestration, LangGraph export, CrewAI export, AutoGen export, Langflow export, Flowise export, authentication, billing, team management, marketplace functionality, or advanced observability until those items are explicitly scheduled.

## MVP-First Philosophy

This repository should grow by proving one semantic transformation at a time.

The first durable artifact is the Intent Graph. If the Intent Graph is useful, stable, and explainable, every downstream generator becomes easier to build. If the Intent Graph is vague or leaky, every future export format will become fragile.

Prefer small, inspectable steps over broad platform surface area:

- First, capture diagrams and descriptions.
- Then infer a structured Intent Graph.
- Then generate a workflow prompt from that graph.
- Then introduce workflow JSON.
- Then map workflow JSON to external orchestration frameworks.
- Only then consider execution runtime concerns.

## Why We Avoid Overengineering

The dangerous failure mode for this project is building infrastructure before proving the semantic core.

Avoid adding abstractions just because the future roadmap is ambitious. The platform will eventually need versioned graph schemas, export adapters, workflow validators, evaluation harnesses, execution runtime state, audit trails, permissions, and deployment controls. Those should be introduced when the product has enough real workflow examples to justify their shape.

For now:

- Keep data models explicit and readable.
- Keep service boundaries narrow.
- Use TODO placeholders for planned capabilities.
- Do not create generic plugin systems prematurely.
- Do not introduce queues, event buses, distributed execution, or complex multi-tenant infrastructure in the MVP scaffold.
- Do not hard-code future framework assumptions into the Intent Graph.

## Development Principles

- The Intent Graph is the semantic source of truth.
- User-facing diagrams are input, not the final representation.
- Generated prompts must be explainable from graph structure.
- Every future export should be treated as a compiler target.
- Prefer boring infrastructure until product learning demands more.
- Keep interfaces typed and contracts documented.
- Make placeholder files clear about what belongs there later.

## Architecture Direction

The target architecture is layered:

1. Frontend diagram workspace
2. API boundary
3. Intent interpretation services
4. Intent Graph schema and validation
5. Prompt generation
6. Workflow JSON generation
7. Export adapters
8. Execution runtime

Only the first five layers matter for the MVP, and only the scaffolding exists today.

## Agent Instructions

When modifying this repository:

- Preserve the MVP boundary unless the user explicitly expands scope.
- Add TODO sections to new placeholder documents and files.
- Prefer contracts and documentation before implementation.
- Keep generated content professional, concise, and easy to revise.
- Avoid adding dependencies without a clear near-term purpose.
- Avoid speculative framework adapters until phases 4 and 5.
- Use TypeScript types for frontend contracts and Pydantic models for backend contracts when implementation begins.
- Treat `docs/mvp.md` as the current source of truth for sequencing.

## Near-Term TODO

- Define a first-pass Intent Graph schema in `docs/intent-graph.md`.
- Decide how React Flow nodes and edges map into backend request payloads.
- Add API contract stubs for diagram submission and intent graph generation.
- Add evaluation examples in `examples/` before attempting automation.
- Create prompt templates in `prompts/` only after the graph schema stabilizes.

