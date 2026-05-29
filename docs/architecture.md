# Architecture

## Overview

This document tracks the intended architecture for the platform. The current repository contains placeholders only.

```text
Frontend Diagram Workspace
-> FastAPI Backend
-> Intent Interpretation Services
-> Intent Graph
-> Prompt Generation
-> Workflow JSON
-> Framework Exporters
-> Execution Runtime
```

## Current MVP Architecture

- `frontend/`: Next.js shell for future React Flow diagram capture.
- `backend/`: FastAPI shell for future intent graph and prompt generation APIs.
- `database/`: PostgreSQL migrations and seed data placeholders.
- `prompts/`: Prompt templates and generation instructions.
- `examples/`: Sample diagrams, descriptions, intent graphs, and generated prompts.

## Architecture Placeholders

### Frontend

TODO: Define canvas state, diagram serialization, validation states, and API integration patterns.

### Backend

TODO: Define request contracts, service boundaries, schema validation, and persistence strategy.

### Database

TODO: Define tables after the Intent Graph schema stabilizes.

### Intent Graph

TODO: Define a versioned graph schema that remains framework-neutral.

### Prompt Generation

TODO: Define deterministic prompt sections derived from graph elements.

### Workflow Exporters

TODO: Add exporters only after workflow JSON exists.

### Execution Runtime

TODO: Defer runtime design until generated workflow artifacts prove useful.

## TODO

- Add C4-style diagrams after the first API contract exists.
- Document module ownership boundaries.
- Define local development and deployment assumptions.
- Add threat model notes before execution runtime work begins.

