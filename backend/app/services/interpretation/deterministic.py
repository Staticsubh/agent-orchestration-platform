"""The deterministic interpreter (backend-plan.md §6.2) — the MVP default.

A rule-based mapper from diagram structure + light description parsing to
``IntentGraphV0``. It is not trying to be clever; it is trying to be
explainable, testable, and good enough to exercise the full loop and serve as
the fixture generator. An LLM-backed interpreter is a future, flag-gated sibling
(§6.4) behind the same Protocol — this one ships now so the whole loop works
with no model, no key, and no network.

It is pure and synchronous (no I/O), so it is fully unit-testable. Description
parsing is keyword/heuristic, not NLP-heavy (a small documented keyword table
plus first-sentence extraction for the goal) — deliberately modest, per
CLAUDE.md's warning against building infrastructure before proving the core.

Where the mapper cannot infer a field an example shows (e.g. an actor's prose
``responsibility``), it leaves it empty — a documented limitation, not a bug.
"""

from __future__ import annotations

import re

from app.models.diagram import DiagramNode, DiagramNodeKind, DiagramPayload
from app.models.intent_graph import (
    Actor,
    Dependency,
    HumanCheckpoint,
    IntentGraphV0,
    OutputSpec,
    RoutingRule,
    SourceRef,
)

from .base import InterpretationResult
from .validation import validate_graph

# --- Documented keyword tables (description heuristics, §6.2) -----------------

# Cadence phrases -> the schedule value to record.
_SCHEDULE_TERMS: dict[str, str] = {
    "daily": "daily",
    "every day": "daily",
    "hourly": "hourly",
    "weekly": "weekly",
    "monthly": "monthly",
}

# Priority phrases -> a normalized constraint token.
_PRIORITY_TERMS: tuple[str, ...] = ("urgent", "higher priority", "high priority")

# Output phrases -> the OutputSpec.type to record.
_OUTPUT_TERMS: dict[str, str] = {
    "executive summary": "Executive Summary",
    "report": "Report",
    "summary": "Summary",
}

# Output-quality adjectives -> notes appended to the OutputSpec.
_OUTPUT_QUALITY_TERMS: tuple[str, ...] = (
    "concise",
    "business-focused",
    "reliable",
)

# A threshold phrase like "exceed 10%" -> a normalized business rule.
_THRESHOLD_RE = re.compile(r"(?:exceed|exceeds|above|over|more than)\s+(\d+)\s*%")


def _actor_name(label: str) -> str:
    """Turn a step label into an actor name. Appends "Agent" unless the label
    already reads as a role/agent, so "Research" -> "Research Agent" while
    "Human Approver" stays as-is. A modest, documented convention (§6.2)."""
    cleaned = label.strip()
    lowered = cleaned.lower()
    if lowered.endswith(("agent", "approver", "team", "service", "system")):
        return cleaned
    return f"{cleaned} Agent"


def _first_sentence_goal(description: str) -> str:
    """Derive a goal from the first sentence of the description (§6.2). Strips a
    leading imperative verb and title-cases the remaining noun phrase, so
    "Monitor competitor pricing daily." -> "Competitor Pricing"."""
    first = re.split(r"[.\n]", description.strip(), maxsplit=1)[0].strip()
    if not first:
        return "Untitled Workflow"
    words = first.split()
    # Drop a trailing cadence word ("... daily") so it does not pollute the goal.
    if words and words[-1].lower() in _SCHEDULE_TERMS:
        words = words[:-1]
    # Drop a leading imperative verb ("Monitor competitor pricing" -> "competitor
    # pricing") using a small, documented verb list; otherwise keep the phrase.
    imperatives = {"monitor", "research", "generate", "create", "build", "review"}
    if words and words[0].lower() in imperatives:
        words = words[1:]
    if not words:
        return "Untitled Workflow"
    phrase = " ".join(words)
    return phrase.title()


class DeterministicInterpreter:
    """Rule-based ``IntentInterpreter`` implementation (the MVP default).

    Satisfies the ``IntentInterpreter`` Protocol structurally (no inheritance).
    """

    def interpret(
        self, diagram: DiagramPayload, description: str
    ) -> InterpretationResult:
        warnings: list[str] = []
        nodes_by_id: dict[str, DiagramNode] = {n.id: n for n in diagram.nodes}

        # --- Drop dangling edges (advisory), keep valid ones ----------------
        valid_edges = []
        for edge in diagram.edges:
            if edge.source not in nodes_by_id or edge.target not in nodes_by_id:
                warnings.append(
                    f"edge '{edge.id}' references an unknown node and was dropped"
                )
                continue
            valid_edges.append(edge)

        # --- Actors from step nodes; human nodes add a Human Approver --------
        actors: list[Actor] = []
        source_refs: list[SourceRef] = []
        actor_name_by_node: dict[str, str] = {}

        for node in diagram.nodes:
            if node.kind == DiagramNodeKind.STEP:
                name = _actor_name(node.label)
                actor_name_by_node[node.id] = name
                actors.append(
                    Actor(name=name, responsibility=node.notes, source_ref=node.id)
                )
                source_refs.append(SourceRef(element=name, diagram_node_id=node.id))
            elif node.kind == DiagramNodeKind.HUMAN:
                # The human node maps to a checkpoint (below) and a human actor.
                name = "Human Approver"
                actor_name_by_node[node.id] = name
                actors.append(Actor(name=name, source_ref=node.id))
                source_refs.append(SourceRef(element=name, diagram_node_id=node.id))
            # decision nodes are routing points, not actors (handled below).

        # --- Routing rules from decision-node out-edges ---------------------
        decision_ids = {
            n.id for n in diagram.nodes if n.kind == DiagramNodeKind.DECISION
        }
        routing_rules: list[RoutingRule] = []
        for edge in valid_edges:
            if edge.source in decision_ids:
                target_label = nodes_by_id[edge.target].label
                target_name = actor_name_by_node.get(edge.target, target_label)
                condition = edge.label or target_label.lower()
                routing_rules.append(
                    RoutingRule(condition=condition, target=target_name)
                )
                source_refs.append(
                    SourceRef(
                        element=f"{condition}->{target_name}",
                        diagram_edge_id=edge.id,
                    )
                )

        # --- Dependencies from non-decision linear edges --------------------
        dependencies: list[Dependency] = []
        for edge in valid_edges:
            if edge.source in decision_ids:
                continue  # already a routing rule
            src = actor_name_by_node.get(edge.source)
            dst = actor_name_by_node.get(edge.target)
            if src and dst:
                dependencies.append(Dependency(from_=src, to=dst))
                source_refs.append(
                    SourceRef(element=f"{src}->{dst}", diagram_edge_id=edge.id)
                )

        # --- Human checkpoints from human nodes -----------------------------
        human_checkpoints: list[HumanCheckpoint] = [
            HumanCheckpoint(stage=n.label, note=n.notes)
            for n in diagram.nodes
            if n.kind == DiagramNodeKind.HUMAN
        ]

        # --- workflow_steps: every node label in diagram order --------------
        workflow_steps = [n.label for n in diagram.nodes]

        # --- Description heuristics -----------------------------------------
        lowered = description.lower()
        goal = _first_sentence_goal(description)

        schedule: str | None = None
        for term, value in _SCHEDULE_TERMS.items():
            if term in lowered:
                schedule = value
                break

        rules: list[str] = []
        threshold = _THRESHOLD_RE.search(lowered)
        if threshold:
            rules.append(f"price_change > {threshold.group(1)}%")

        constraints: list[str] = []
        if any(term in lowered for term in _PRIORITY_TERMS):
            constraints.append("urgent_requests_prioritized")

        output: OutputSpec | None = None
        for term, type_name in _OUTPUT_TERMS.items():
            if term in lowered:
                quality = [q for q in _OUTPUT_QUALITY_TERMS if q in lowered]
                notes = ", ".join(quality) if quality else None
                output = OutputSpec(type=type_name, notes=notes)
                break

        graph = IntentGraphV0(
            goal=goal,
            actors=actors,
            dependencies=dependencies,
            rules=rules,
            routing_rules=routing_rules,
            constraints=constraints,
            human_checkpoints=human_checkpoints,
            workflow_steps=workflow_steps,
            output=output,
            schedule=schedule,
            source_refs=source_refs,
        )

        # Fold advisory validation findings into the warnings surfaced to the
        # client (blocking findings from the deterministic mapper would be a bug
        # and are caught by tests).
        result = validate_graph(graph)
        warnings.extend(result.advisory)

        return InterpretationResult(graph=graph, warnings=warnings)
