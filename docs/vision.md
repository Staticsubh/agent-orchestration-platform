# Product Vision

## What We Are Building

The Intent-to-Agent-Orchestration Platform helps teams move from business workflow understanding to agent-ready orchestration assets.

Users will draw a workflow diagram and describe the business intent behind it. The system will infer what the workflow means, identify the roles and decisions involved, and generate a structured Intent Graph. That graph becomes the semantic foundation for workflow prompts, workflow JSON, and eventually exports into frameworks such as LangGraph, CrewAI, AutoGen, Langflow, and Flowise.

The platform is not trying to compete with visual flow builders by giving users more boxes and wires. It is trying to reduce the amount of manual orchestration work required before a useful agent workflow can exist.

## Why This Matters

Most organizations do not begin with agent architecture. They begin with business processes:

- A support escalation path
- A claims review workflow
- A lead qualification process
- A compliance approval path
- A research and reporting loop

Today, translating those processes into agents requires a mix of process analysis, prompt writing, tool design, state modeling, and framework-specific implementation. That creates a wide gap between business intent and executable automation.

This project exists to close that gap.

## Long-Term Vision

The long-term platform should be able to generate:

- Intent Graphs
- Agent Architectures
- Workflow Prompts
- LangGraph Workflows
- CrewAI Workflows
- AutoGen Workflows
- Langflow Exports
- Flowise Exports

Each generated artifact should be traceable back to the original diagram, description, and Intent Graph. This traceability matters because agent workflows are only useful when teams can inspect, revise, and trust them.

## MVP-First Philosophy

The first version should prove the smallest valuable semantic loop:

```text
Diagram + Description
-> Intent Graph
-> Generated Workflow Prompt
```

This is enough to answer the core product question: can the system understand a workflow well enough to produce a useful, explainable prompt?

If that loop works, the product can expand into workflow JSON, framework adapters, execution runtime, and collaboration features. If that loop does not work, the rest of the platform would only add complexity around an unproven core.

## Incremental Development Strategy

Development should proceed in narrow, validated phases:

1. Establish the Intent Graph schema.
2. Capture diagram and description inputs.
3. Generate a first-pass Intent Graph.
4. Generate a workflow prompt from the Intent Graph.
5. Collect examples and refine the schema.
6. Produce workflow JSON as an intermediate representation.
7. Add framework-specific exporters.
8. Add execution runtime only after exported workflows are useful.

The strategy is to make each layer valuable before adding the next one.

## Why We Are Avoiding Overengineering

This product has a large future surface area, which makes premature architecture especially tempting. We should resist that temptation.

The early risk is not whether we can add more adapters, build a runtime, or create a polished canvas. The early risk is whether we can preserve meaning from user intent through generated workflow artifacts.

For that reason, the early repository should avoid:

- Generic plugin systems
- Premature multi-tenant abstractions
- Complex workflow execution infrastructure
- Heavy event-driven architecture
- Framework-specific assumptions inside the Intent Graph
- Large UI surfaces before the core transformation is validated

Boring, clear structure is an advantage at this stage.

## Future Roadmap

The future platform can grow into:

- Diagram understanding and semantic graph extraction
- Intent Graph versioning and validation
- Prompt generation with explainable traceability
- Workflow JSON as a stable intermediate representation
- Export adapters for LangGraph, CrewAI, AutoGen, Langflow, and Flowise
- Human review and approval workflows
- Execution runtime and monitoring
- Collaboration, templates, and organization controls

Each step should be earned by the maturity of the previous step.

## TODO

- Define target users and first use cases.
- Add sample workflows from real business domains.
- Clarify the difference between diagram structure and semantic intent.
- Define product success metrics for the MVP.
- Add non-goals for the first release.

