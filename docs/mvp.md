# MVP Plan

## MVP Definition

The MVP proves one focused transformation:

```text
Diagram + Description
-> Intent Graph
-> Generated Workflow Prompt
```

The MVP is not a general-purpose agent builder, no-code automation suite, execution runtime, or framework exporter. It is a semantic transformation product.

## Core Hypothesis

If users provide a workflow diagram and a short business description, the system can produce an Intent Graph that is specific enough to generate a useful workflow prompt.

The Intent Graph is the first product primitive. It should capture what the workflow is trying to accomplish, who or what participates, what decisions matter, what data moves through the process, and where human review or system action is expected.

## MVP-First Philosophy

The MVP should be small enough that every feature can be judged against the core hypothesis.

Useful questions:

- Does this improve the quality of the Intent Graph?
- Does this make generated prompts more reliable?
- Does this make the transformation easier to inspect?
- Does this help us learn from real workflow examples?

If the answer is no, the work probably belongs in a later phase.

## What Is In Scope

- Repository structure and documentation.
- Frontend shell for a future diagram workspace.
- Backend shell for future FastAPI contracts.
- PostgreSQL service placeholder.
- Intent Graph documentation placeholder.
- Prompt template placeholder.
- Example workflow placeholder.
- Clear phase roadmap.

## What Is Out Of Scope

- Agent execution.
- LangGraph implementation.
- CrewAI implementation.
- AutoGen implementation.
- Langflow or Flowise export generation.
- Authentication and organization management.
- Billing.
- Background job orchestration.
- Full collaboration or version history.
- Production deployment automation.

## Phase Roadmap

### Phase 1: Diagram -> Intent Graph

Goal: transform user-supplied diagram structure and description into a structured Intent Graph.

Expected outputs:

- Initial Intent Graph schema.
- React Flow payload contract.
- Backend request and response contract.
- Example diagrams and expected graph outputs.
- Manual review loop for graph quality.

Success criteria:

- The graph preserves business meaning, not just visual node layout.
- The graph can be inspected and revised by a human.
- The graph is independent of any one orchestration framework.

### Phase 2: Intent Graph -> Prompt Generation

Goal: generate a high-quality workflow prompt from the Intent Graph.

Expected outputs:

- Prompt template strategy.
- Mapping rules from graph elements to prompt sections.
- Generated prompt examples.
- Quality checklist for prompt completeness.

Success criteria:

- Generated prompts are specific, structured, and explainable.
- Each prompt section can be traced back to graph elements.
- Prompt generation does not require framework-specific assumptions.

### Phase 3: Intent Graph -> Workflow JSON

Goal: create a framework-neutral workflow JSON representation.

Expected outputs:

- Workflow JSON schema.
- Compiler mapping from Intent Graph to workflow JSON.
- Validation rules.
- Example workflow JSON artifacts.

Success criteria:

- Workflow JSON is structured enough for exporters.
- Workflow JSON avoids leaking implementation details from a single target framework.
- Workflow JSON can be tested with deterministic fixtures.

### Phase 4: Workflow JSON -> LangGraph/CrewAI

Goal: compile workflow JSON into framework-specific workflow definitions.

Expected outputs:

- LangGraph exporter.
- CrewAI exporter.
- Export validation fixtures.
- Documentation for framework-specific limitations.

Success criteria:

- Exporters are adapters, not the semantic source of truth.
- Generated artifacts remain traceable to workflow JSON and Intent Graph.
- Framework-specific behavior is documented clearly.

### Phase 5: Execution Runtime

Goal: run generated workflows with state, observability, review, and safety controls.

Expected outputs:

- Execution service design.
- Runtime state model.
- Human approval checkpoints.
- Logs, traces, and evaluation hooks.
- Operational safety model.

Success criteria:

- Runtime behavior is observable and controllable.
- Users can inspect workflow decisions.
- Execution does not obscure the original intent model.

## Incremental Development Strategy

The team should build in thin vertical slices:

1. Start with one workflow example.
2. Model it manually as an Intent Graph.
3. Generate a prompt from that graph.
4. Compare the prompt against user expectations.
5. Generalize only after repeated examples show the same pattern.

This keeps the product grounded in real workflows instead of imagined platform needs.

## Why We Are Avoiding Overengineering

The final platform may need many advanced systems, but the MVP needs clarity.

Premature abstractions can make the product harder to learn from. A generic exporter system, complex runtime, or heavily normalized database may look professional, but it can slow down the search for the right Intent Graph model.

The right early architecture is simple, typed, documented, and easy to replace.

## Non-Goals

The MVP is NOT intended to:

- Execute workflows

- Replace LangGraph

- Replace CrewAI

- Replace BPMN systems

- Replace workflow automation platforms

- Generate production-ready agent code

- Support enterprise deployment

The MVP exists only to validate semantic workflow understanding.

## TODO

- Select the first three business workflow examples.
- Draft the first Intent Graph schema.
- Decide which graph fields are required for prompt generation.
- Define MVP evaluation criteria.
- Add API contract examples after the schema draft exists.

