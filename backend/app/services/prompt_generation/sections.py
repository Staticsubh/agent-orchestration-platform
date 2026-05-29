"""Prompt section builders (backend-plan.md §7.1).

Each builder is a pure function ``IntentGraphV0 -> PromptSection | None`` that
returns ``None`` when its source data is absent. ``generator.py`` runs them in a
fixed order and joins the non-null sections into the final prompt. Splitting one
builder per section keeps each independently unit-testable and lets the ordered
list in ``generator.py`` read as a table of contents.

Each builder attaches ``source_refs`` back to the graph elements it consumed, so
traceability falls out of the structure for free (§7.2): the "Roles" section
references its actors, "Routing Rules" references its rules, etc. Determinism is
a hard requirement (§7.3) — no timestamps, no randomness, stable ordering — so
the same graph always yields a byte-identical prompt.
"""

from __future__ import annotations

from app.models.intent_graph import IntentGraphV0, SourceRef
from app.models.prompt import PromptSection


def build_objective(graph: IntentGraphV0) -> PromptSection | None:
    """Section 1 — Objective. Always emitted (``goal`` is required). Folds in
    ``schedule`` when present (Example 1's "daily")."""
    goal = graph.goal.strip()
    if not goal:
        return None
    if graph.schedule:
        body = f"Create a workflow for: {goal}. Run {graph.schedule}."
    else:
        body = f"Create a workflow for: {goal}."
    return PromptSection(
        title="Objective",
        body=body,
        source_refs=[SourceRef(element="goal")],
    )


def build_roles(graph: IntentGraphV0) -> PromptSection | None:
    """Section 2 — Roles and Responsibilities. One block per actor; an actor's
    responsibility becomes a bullet when present (Example 1), else just the
    name (Examples 2-4)."""
    if not graph.actors:
        return None
    blocks: list[str] = []
    refs: list[SourceRef] = []
    for actor in graph.actors:
        if actor.responsibility:
            blocks.append(f"{actor.name}:\n- {actor.responsibility}.")
        else:
            blocks.append(f"{actor.name}:")
        refs.append(
            SourceRef(element=actor.name, diagram_node_id=actor.source_ref)
        )
    return PromptSection(
        title="Roles and Responsibilities",
        body="\n\n".join(blocks),
        source_refs=refs,
    )


def build_execution_order(graph: IntentGraphV0) -> PromptSection | None:
    """Section 3 — Execution Order. Prefers explicit ``dependencies`` (Example
    1); falls back to ``workflow_steps`` (Example 3). Emitted when either is
    present."""
    if graph.dependencies:
        body = "\n".join(f"{dep.from_} → {dep.to}" for dep in graph.dependencies)
        return PromptSection(
            title="Execution Order",
            body=body,
            source_refs=[
                SourceRef(element=f"{dep.from_}->{dep.to}")
                for dep in graph.dependencies
            ],
        )
    if graph.workflow_steps:
        body = " → ".join(graph.workflow_steps)
        return PromptSection(
            title="Execution Order",
            body=body,
            source_refs=[SourceRef(element=step) for step in graph.workflow_steps],
        )
    return None


def build_routing_rules(graph: IntentGraphV0) -> PromptSection | None:
    """Section 4 — Routing Rules. One bullet per branch (Example 2)."""
    if not graph.routing_rules:
        return None
    body = "\n".join(
        f"- If {rule.condition}, route to {rule.target}."
        for rule in graph.routing_rules
    )
    return PromptSection(
        title="Routing Rules",
        body=body,
        source_refs=[
            SourceRef(element=f"{rule.condition}->{rule.target}")
            for rule in graph.routing_rules
        ],
    )


def build_business_rules(graph: IntentGraphV0) -> PromptSection | None:
    """Section 5 — Business Rules. Free-form rules passed through verbatim
    (Example 1's "price_change > 10%")."""
    if not graph.rules:
        return None
    body = "\n".join(f"- {rule}" for rule in graph.rules)
    return PromptSection(
        title="Business Rules",
        body=body,
        source_refs=[SourceRef(element=rule) for rule in graph.rules],
    )


def build_constraints(graph: IntentGraphV0) -> PromptSection | None:
    """Section 6 — Constraints (Example 2's "urgent_requests_prioritized")."""
    if not graph.constraints:
        return None
    body = "\n".join(f"- {constraint}" for constraint in graph.constraints)
    return PromptSection(
        title="Constraints",
        body=body,
        source_refs=[SourceRef(element=c) for c in graph.constraints],
    )


def build_human_checkpoints(graph: IntentGraphV0) -> PromptSection | None:
    """Section 7 — Human Review Checkpoints (Example 3's "Approval")."""
    if not graph.human_checkpoints:
        return None
    lines: list[str] = []
    for checkpoint in graph.human_checkpoints:
        if checkpoint.note:
            lines.append(f"- {checkpoint.stage}: {checkpoint.note}")
        else:
            lines.append(f"- {checkpoint.stage}")
    return PromptSection(
        title="Human Review Checkpoints",
        body="\n".join(lines),
        source_refs=[
            SourceRef(element=cp.stage) for cp in graph.human_checkpoints
        ],
    )


def build_output_requirements(graph: IntentGraphV0) -> PromptSection | None:
    """Section 8 — Output Requirements (Example 4's "Executive Summary")."""
    if graph.output is None:
        return None
    if graph.output.notes:
        body = f"{graph.output.type}\n- {graph.output.notes}"
    else:
        body = graph.output.type
    return PromptSection(
        title="Output Requirements",
        body=body,
        source_refs=[SourceRef(element=graph.output.type)],
    )
