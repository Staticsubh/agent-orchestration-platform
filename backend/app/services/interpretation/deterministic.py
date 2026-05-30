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
    "Human Approver" stays as-is. A modest, documented convention (§6.2).

    NOTE: ``system`` nodes do NOT use this helper — a system is a *named*
    external tool (e.g. "CRM", "Pricing API"), so its label becomes the actor
    name verbatim (see ``interpret``)."""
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

        # --- Terminal-node detection (for the `data` -> output rule) ---------
        # A node is *terminal* (an output sink) when it has at least one incoming
        # edge and no outgoing edge to a node that represents further work. An
        # outgoing edge to a pure `start`/`end`/`trigger` marker does NOT
        # disqualify it, so "... -> Report (data) -> End" still treats Report as
        # the output. `trigger` is a start-like marker (the workflow initiator),
        # so it is grouped with start/end here and everywhere markers are
        # excluded. Computed over valid edges so dropped (dangling) edges never
        # affect it.
        _marker_node_ids = {
            n.id
            for n in diagram.nodes
            if n.kind
            in (
                DiagramNodeKind.START,
                DiagramNodeKind.END,
                DiagramNodeKind.TRIGGER,
            )
        }
        has_incoming = {e.target for e in valid_edges}
        has_work_outgoing = {
            e.source for e in valid_edges if e.target not in _marker_node_ids
        }

        def _is_terminal(node_id: str) -> bool:
            return node_id in has_incoming and node_id not in has_work_outgoing

        # `data` nodes that map to the workflow output (terminal). Tracked so we
        # later exclude them from workflow_steps (they are an output, not a step)
        # and pick the LAST such node as the OutputSpec when no description-based
        # output was found.
        data_output_node_ids: list[str] = []

        # --- Actors from step nodes; human nodes add a Human Approver;
        #     system nodes add the named tool as an actor (label as-is) -------
        actors: list[Actor] = []
        source_refs: list[SourceRef] = []
        actor_name_by_node: dict[str, str] = {}

        for node in diagram.nodes:
            if node.kind in (DiagramNodeKind.STEP, DiagramNodeKind.AGENT):
                # `step` and `agent` are treated identically for actor creation:
                # both produce an actor via the "<label> Agent" convention
                # (_actor_name appends "Agent" unless the label already reads as
                # an agent/role). The kinds stay distinct in the taxonomy for the
                # USER's semantic clarity and for future LLM-specific handling;
                # an `agent` IS an AI/LLM agent, a `step` is a generic unit of
                # work. Both join dependencies like any participant.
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
            elif node.kind in (DiagramNodeKind.SYSTEM, DiagramNodeKind.TOOL):
                # `system` (an external system) and `tool` (a function/tool an
                # agent calls) are both named participants. Their label is used
                # AS-IS (no "Agent" suffix) because it is already a proper name
                # like "CRM", "Pricing API", or "web_search". They join
                # dependencies like a step. The kinds stay distinct for the
                # user's semantic clarity (a tool is invoked by an agent; a
                # system is an external dependency) and for future handling.
                name = node.label.strip()
                actor_name_by_node[node.id] = name
                actors.append(
                    Actor(name=name, responsibility=node.notes, source_ref=node.id)
                )
                source_refs.append(SourceRef(element=name, diagram_node_id=node.id))
            elif node.kind == DiagramNodeKind.DATA:
                # A data artifact. If TERMINAL (output sink — only incoming work
                # edges, save for edges into end/start markers) it maps to the
                # workflow output; otherwise it is a data INPUT that stays a
                # workflow-step participant but is NOT made an actor. Either way
                # a `data` node never becomes an actor, so it is absent from
                # actor_name_by_node and therefore never creates a dependency
                # endpoint (keeping the graph valid — see validation.py).
                if _is_terminal(node.id):
                    data_output_node_ids.append(node.id)
            # decision nodes are routing points, not actors (handled below).
            # start/end/trigger are pure markers: never actors, never dependency
            # endpoints; they only anchor ordering (handled implicitly — they
            # are absent from actor_name_by_node, so edges touching them yield
            # no dependency, and they are excluded from workflow_steps below).
            # `trigger` is the workflow's initiator and is treated exactly like
            # `start`: a schedule cue in its label/notes is NOT parsed here (the
            # description-based schedule parsing already handles cadence), keeping
            # trigger a simple start-like marker.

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

        # --- workflow_steps: node labels in diagram order, minus pure markers
        #     (start/end/trigger) and terminal `data` outputs (an output is not a
        #     step). Decision/human/system/tool/step/agent and data INPUTS
        #     remain, matching the "every meaningful node is a step" intuition the
        #     examples rely on. `trigger` is a marker (the initiator), so it is
        #     excluded like start/end.
        _marker_kinds = {
            DiagramNodeKind.START,
            DiagramNodeKind.END,
            DiagramNodeKind.TRIGGER,
        }
        workflow_steps = [
            n.label
            for n in diagram.nodes
            if n.kind not in _marker_kinds and n.id not in data_output_node_ids
        ]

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
        # Structural fallback: a terminal `data` node is an explicit output
        # artifact. Use the LAST such node's label as the output type when the
        # description did not already name one (description wins — it can carry
        # quality notes). Also record its traceability ref.
        if output is None and data_output_node_ids:
            out_node_id = data_output_node_ids[-1]
            out_label = nodes_by_id[out_node_id].label
            output = OutputSpec(type=out_label)
            source_refs.append(
                SourceRef(element=out_label, diagram_node_id=out_node_id)
            )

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
