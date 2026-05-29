# Intent-to-Agent-Orchestration Platform

A semantic workflow design platform for turning business intent and diagrams into structured intent graphs, high-quality workflow prompts, and eventually executable agent orchestration assets.

This repository is intentionally MVP-first. The first product slice is:

```text
Diagram + Description
-> Intent Graph
-> Generated Workflow Prompt
```

The project is not a Langflow or Flowise clone. The long-term goal is not to make users wire low-level blocks together forever. The goal is to understand what a business workflow means, represent that meaning explicitly, and use that representation to generate dependable orchestration artifacts.

## Initial Scope

This starter repository contains structure, documentation, and placeholder application files only. It does not implement intent graph generation, prompt generation, workflow export, agent execution, or runtime scheduling yet.

## Tech Stack

- Frontend: Next.js, React, TypeScript, React Flow
- Backend: FastAPI, Python
- Database: PostgreSQL
- Future workflow targets: LangGraph, CrewAI, AutoGen, Langflow, Flowise

## Repository Layout

```text
agent-orchestration-platform/
├── CLAUDE.md
├── docs/
├── frontend/
├── backend/
├── database/
├── examples/
├── prompts/
└── scripts/
```

## MVP Roadmap

1. Phase 1: Diagram -> Intent Graph
2. Phase 2: Intent Graph -> Prompt Generation
3. Phase 3: Intent Graph -> Workflow JSON
4. Phase 4: Workflow JSON -> LangGraph/CrewAI
5. Phase 5: Execution Runtime

## Local Development

The starter files are designed so the repo can grow into a containerized local environment.

```bash
docker compose up --build
```

This command is a future-facing development target. The current scaffold includes minimal app shells and TODO placeholders.

## TODO

- Define the first version of the intent graph schema.
- Add a diagram ingestion contract for React Flow nodes and edges.
- Add backend API contracts without implementing generation logic.
- Add lightweight persistence for saved diagrams and generated intent graphs.
- Add test scaffolding once the first endpoint contract is selected.

