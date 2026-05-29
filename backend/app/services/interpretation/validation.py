"""Cross-field graph validation (backend-plan.md §6.3).

The rules the bare Pydantic model (§3.2) cannot express because they are
cross-field. Used in two places:
  - inside interpretation, to populate non-blocking ``warnings``;
  - on entry to ``generate-prompt``, to reject incoherent graphs with
    ``409 intent_graph_invalid``.

This is the "Define validation rules" TODO from docs/intent-graph.md. Two
severities: ``blocking`` (a graph that cannot generate a meaningful prompt — an
interpreter that produces these is a bug) and ``advisory`` (surfaced as
warnings, never blocks).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.models.intent_graph import IntentGraphV0


class ValidationResult(BaseModel):
    """Structured outcome the route layer maps to a 409 (blocking) and/or
    response warnings (advisory)."""

    model_config = ConfigDict(extra="forbid")

    blocking: list[str] = []
    advisory: list[str] = []

    @property
    def is_valid(self) -> bool:
        """True when nothing blocks prompt generation."""
        return not self.blocking


def _known_names(graph: IntentGraphV0) -> set[str]:
    """Names a dependency/routing target may legitimately resolve to: actor
    names or workflow-step labels (backend-plan §6.3)."""
    names = {actor.name for actor in graph.actors}
    names.update(graph.workflow_steps)
    return names


def validate_graph(graph: IntentGraphV0) -> ValidationResult:
    """Apply the cross-field rules and return a structured result."""
    blocking: list[str] = []
    advisory: list[str] = []

    # --- Blocking ---------------------------------------------------------
    if not graph.goal or not graph.goal.strip():
        blocking.append("goal must be non-empty")

    if not graph.actors and not graph.workflow_steps:
        blocking.append(
            "graph must have at least one actor or workflow step to generate "
            "a meaningful prompt"
        )

    known = _known_names(graph)

    for rule in graph.routing_rules:
        if rule.target not in known:
            blocking.append(
                f"routing rule target '{rule.target}' does not resolve to a "
                f"known actor or workflow step"
            )

    for dep in graph.dependencies:
        if dep.from_ not in known:
            blocking.append(
                f"dependency source '{dep.from_}' does not resolve to a known "
                f"actor or workflow step"
            )
        if dep.to not in known:
            blocking.append(
                f"dependency target '{dep.to}' does not resolve to a known "
                f"actor or workflow step"
            )

    # --- Advisory ---------------------------------------------------------
    seen: set[str] = set()
    for actor in graph.actors:
        if actor.name in seen:
            advisory.append(f"duplicate actor name '{actor.name}'")
        seen.add(actor.name)

    if graph.workflow_steps:
        steps = set(graph.workflow_steps)
        for checkpoint in graph.human_checkpoints:
            if checkpoint.stage not in steps:
                advisory.append(
                    f"human checkpoint stage '{checkpoint.stage}' is not one of "
                    f"the workflow steps"
                )

    return ValidationResult(blocking=blocking, advisory=advisory)
