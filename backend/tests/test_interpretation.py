"""Deterministic interpreter tests (backend-plan.md §6.2).

Acceptance bar (§6.2): feeding each example's diagram + description produces a
graph equal to — or a documented superset of — that example's Expected Intent
Graph on the INFERABLE subset. Where the deterministic mapper cannot infer a
field an example shows (prose ``responsibility``, exact ``goal`` wording), the
test asserts structural equality on the inferable part and records the gap as a
known limitation rather than a failure.

Pure tests — no TestClient, no network, no DB. The interpreter is synchronous.
"""

from __future__ import annotations

from app.models.diagram import DiagramPayload
from app.models.intent_graph import IntentGraphV0
from app.services.interpretation import (
    DeterministicInterpreter,
    validate_graph,
)
from app.services.interpretation.deterministic import _actor_name
from tests.conftest import EXAMPLE_INPUTS


def _interpret(name: str):
    diagram, description = EXAMPLE_INPUTS[name]()
    return DeterministicInterpreter().interpret(diagram, description)


# --- General properties across all examples ----------------------------------


def test_all_examples_produce_valid_graphs() -> None:
    """The deterministic interpreter must never emit a graph that fails
    BLOCKING validation — that would be a bug (§6.3)."""
    for name in EXAMPLE_INPUTS:
        result = _interpret(name)
        assert validate_graph(result.graph).is_valid, name


def test_interpretation_is_deterministic() -> None:
    """Same input -> identical graph (no randomness, stable ordering)."""
    for name in EXAMPLE_INPUTS:
        diagram, description = EXAMPLE_INPUTS[name]()
        a = DeterministicInterpreter().interpret(diagram, description)
        b = DeterministicInterpreter().interpret(diagram, description)
        assert a.model_dump() == b.model_dump(), name


def test_source_refs_are_populated_for_structural_mappings() -> None:
    """Actors (from nodes) and edges carry traceability refs from day one
    (§6.2, frontend-plan §6.1)."""
    result = _interpret("example_01_competitor_monitoring")
    node_refs = [r for r in result.graph.source_refs if r.diagram_node_id]
    edge_refs = [r for r in result.graph.source_refs if r.diagram_edge_id]
    assert len(node_refs) == 3  # three step nodes
    assert len(edge_refs) == 2  # two edges
    # Every actor links back to its originating node id.
    for actor in result.graph.actors:
        assert actor.source_ref is not None


# --- Example 1: Competitor Monitoring ----------------------------------------


def test_example_01_inferable_subset() -> None:
    g = _interpret("example_01_competitor_monitoring").graph
    # Actors named by the "<label> Agent" convention (§6.2).
    assert [a.name for a in g.actors] == [
        "Research Agent",
        "Validation Agent",
        "Notification Agent",
    ]
    # Linear edges -> dependencies, matching the example exactly.
    assert [(d.from_, d.to) for d in g.dependencies] == [
        ("Research Agent", "Validation Agent"),
        ("Validation Agent", "Notification Agent"),
    ]
    # Description heuristics: schedule + threshold rule, matching the example.
    assert g.schedule == "daily"
    assert g.rules == ["price_change > 10%"]
    # KNOWN GAP: responsibility prose ("Collect competitor pricing") is not
    # inferable from the diagram; the example shows it, the mapper leaves it None.
    assert all(a.responsibility is None for a in g.actors)


# --- Example 2: Customer Support Routing -------------------------------------


def test_example_02_inferable_subset() -> None:
    g = _interpret("example_02_support_routing").graph
    # The decision node ("Classification") is NOT an actor; its labeled
    # out-edges become routing rules matching the example exactly.
    assert [(r.condition, r.target) for r in g.routing_rules] == [
        ("billing", "Billing Agent"),
        ("technical", "Technical Agent"),
    ]
    assert g.constraints == ["urgent_requests_prioritized"]
    # KNOWN SUPERSET: the plain "Customer Query" step also becomes an actor,
    # which the example omits. Documented in §6.2 ("documented superset").
    assert "Customer Query Agent" in [a.name for a in g.actors]
    assert "Billing Agent" in [a.name for a in g.actors]
    assert "Technical Agent" in [a.name for a in g.actors]


# --- Example 3: Compliance Review --------------------------------------------


def test_example_03_inferable_subset() -> None:
    g = _interpret("example_03_compliance_review").graph
    # Human node -> a checkpoint AND a "Human Approver" actor, matching example.
    assert [c.stage for c in g.human_checkpoints] == ["Approval"]
    assert "Human Approver" in [a.name for a in g.actors]
    # workflow_steps are node labels in diagram order, matching the example.
    assert g.workflow_steps == ["Document Upload", "Review", "Approval"]


# --- Example 4: Research and Reporting ---------------------------------------


def test_example_04_inferable_subset() -> None:
    g = _interpret("example_04_research_reporting").graph
    # Output term detected from the description, matching the example's type.
    assert g.output is not None
    assert g.output.type == "Executive Summary"
    # SUPERSET: quality adjectives ("concise", "business-focused") are captured
    # as output notes — richer than the example, never contradicting it.
    assert g.output.notes is not None
    assert "concise" in g.output.notes


# --- Targeted unit coverage of the heuristics --------------------------------


def test_actor_name_convention() -> None:
    assert _actor_name("Research") == "Research Agent"
    assert _actor_name("Billing") == "Billing Agent"
    # Already role-like -> left untouched.
    assert _actor_name("Human Approver") == "Human Approver"
    assert _actor_name("Sales Team") == "Sales Team"


def test_dangling_edge_is_dropped_with_warning() -> None:
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [{"id": "n1", "kind": "step", "label": "Only"}],
            "edges": [{"id": "e1", "source": "n1", "target": "ghost"}],
        }
    )
    result = DeterministicInterpreter().interpret(diagram, "Do a thing.")
    assert result.graph.dependencies == []
    assert any("unknown node" in w for w in result.warnings)


def test_minimal_diagram_still_produces_valid_graph() -> None:
    """A single step node + a description yields a valid, prompt-able graph."""
    diagram = DiagramPayload.model_validate(
        {"nodes": [{"id": "n1", "kind": "step", "label": "Collect"}], "edges": []}
    )
    result = DeterministicInterpreter().interpret(
        diagram, "Collect data from the API."
    )
    assert validate_graph(result.graph).is_valid
    assert isinstance(result.graph, IntentGraphV0)


# --- New node kinds: system / data / start / end -----------------------------


def test_system_node_becomes_actor_with_label_as_is() -> None:
    """A `system` node maps to an actor whose name is the label VERBATIM — no
    "Agent" suffix — because it is a named external tool (e.g. "Pricing API").
    It participates in dependencies like a step."""
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n1", "kind": "step", "label": "Research"},
                {"id": "n2", "kind": "system", "label": "Pricing API"},
            ],
            "edges": [{"id": "e1", "source": "n1", "target": "n2"}],
        }
    )
    result = DeterministicInterpreter().interpret(diagram, "Look up pricing.")
    g = result.graph
    names = [a.name for a in g.actors]
    # Label used as-is (no "Agent" suffix), alongside the step's "Research Agent".
    assert "Pricing API" in names
    assert "Pricing API Agent" not in names
    # The system joins dependencies like any participant.
    assert ("Research Agent", "Pricing API") in [(d.from_, d.to) for d in g.dependencies]
    # It carries a traceability ref back to its node.
    assert any(
        r.diagram_node_id == "n2" and r.element == "Pricing API"
        for r in g.source_refs
    )
    assert validate_graph(g).is_valid


def test_terminal_data_node_becomes_output() -> None:
    """A `data` node with incoming-but-no-outgoing edges is an output sink and
    maps to OutputSpec; it is NOT an actor and NOT a workflow step."""
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n1", "kind": "step", "label": "Compile"},
                {"id": "n2", "kind": "data", "label": "Final Report"},
            ],
            "edges": [{"id": "e1", "source": "n1", "target": "n2"}],
        }
    )
    # No output term in the description, so the terminal data node supplies it.
    result = DeterministicInterpreter().interpret(diagram, "Compile the numbers.")
    g = result.graph
    assert g.output is not None
    assert g.output.type == "Final Report"
    # The data artifact is neither an actor nor a workflow step.
    assert "Final Report" not in [a.name for a in g.actors]
    assert "Final Report" not in g.workflow_steps
    # The edge into a non-actor data node creates no (dangling) dependency.
    assert g.dependencies == []
    assert validate_graph(g).is_valid


def test_description_output_wins_over_terminal_data_node() -> None:
    """A description-named output (which can carry quality notes) takes
    precedence over the structural terminal-data fallback."""
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n1", "kind": "step", "label": "Compile"},
                {"id": "n2", "kind": "data", "label": "Spreadsheet"},
            ],
            "edges": [{"id": "e1", "source": "n1", "target": "n2"}],
        }
    )
    result = DeterministicInterpreter().interpret(
        diagram, "Compile the data into a concise executive summary."
    )
    g = result.graph
    assert g.output is not None
    assert g.output.type == "Executive Summary"  # description term, not "Spreadsheet"
    assert g.output.notes is not None and "concise" in g.output.notes


def test_non_terminal_data_node_is_step_not_actor() -> None:
    """A `data` INPUT (has an outgoing edge) stays a workflow-step participant
    but is NOT made an actor."""
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n1", "kind": "data", "label": "Raw Feed"},
                {"id": "n2", "kind": "step", "label": "Process"},
            ],
            "edges": [{"id": "e1", "source": "n1", "target": "n2"}],
        }
    )
    result = DeterministicInterpreter().interpret(diagram, "Process the feed.")
    g = result.graph
    assert "Raw Feed" not in [a.name for a in g.actors]
    assert "Raw Feed" in g.workflow_steps  # a participant, not an actor
    # Input data node is not an actor, so its out-edge yields no dependency.
    assert g.dependencies == []
    assert validate_graph(g).is_valid


def test_start_end_markers_are_not_actors_and_graph_stays_valid() -> None:
    """`start`/`end` are pure markers: never actors, never dependency endpoints,
    and excluded from workflow_steps. The resulting graph must pass blocking
    validation (no bogus "Start Agent" / dangling endpoints)."""
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n0", "kind": "start", "label": "Start"},
                {"id": "n1", "kind": "step", "label": "Ingest"},
                {"id": "n2", "kind": "step", "label": "Transform"},
                {"id": "n3", "kind": "end", "label": "End"},
            ],
            "edges": [
                {"id": "e1", "source": "n0", "target": "n1"},
                {"id": "e2", "source": "n1", "target": "n2"},
                {"id": "e3", "source": "n2", "target": "n3"},
            ],
        }
    )
    result = DeterministicInterpreter().interpret(diagram, "Run the pipeline.")
    g = result.graph
    names = [a.name for a in g.actors]
    # No marker actors of any spelling.
    assert names == ["Ingest Agent", "Transform Agent"]
    assert "Start Agent" not in names and "End Agent" not in names
    assert "Start" not in names and "End" not in names
    # Markers excluded from workflow_steps.
    assert g.workflow_steps == ["Ingest", "Transform"]
    # Only the step-to-step edge becomes a dependency; start/end edges do not.
    assert [(d.from_, d.to) for d in g.dependencies] == [
        ("Ingest Agent", "Transform Agent")
    ]
    # Critically: must pass blocking validation (no dangling endpoints).
    assert validate_graph(g).is_valid


def test_combined_new_kinds_graph_is_valid() -> None:
    """A diagram exercising every new kind at once still produces a valid graph
    with the expected actor set."""
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n0", "kind": "start", "label": "Start"},
                {"id": "n1", "kind": "data", "label": "Lead List"},
                {"id": "n2", "kind": "step", "label": "Enrich"},
                {"id": "n3", "kind": "system", "label": "CRM"},
                {"id": "n4", "kind": "data", "label": "Enriched Leads"},
                {"id": "n5", "kind": "end", "label": "End"},
            ],
            "edges": [
                {"id": "e1", "source": "n0", "target": "n1"},
                {"id": "e2", "source": "n1", "target": "n2"},
                {"id": "e3", "source": "n2", "target": "n3"},
                {"id": "e4", "source": "n3", "target": "n4"},
                {"id": "e5", "source": "n4", "target": "n5"},
            ],
        }
    )
    result = DeterministicInterpreter().interpret(diagram, "Enrich the leads.")
    g = result.graph
    names = [a.name for a in g.actors]
    # step -> "<label> Agent"; system -> label as-is; data/start/end -> not actors.
    assert names == ["Enrich Agent", "CRM"]
    # Terminal data node ("Enriched Leads") is the output, not a step/actor.
    assert g.output is not None and g.output.type == "Enriched Leads"
    assert "Enriched Leads" not in g.workflow_steps
    # Non-terminal data input stays a step; markers are excluded.
    assert g.workflow_steps == ["Lead List", "Enrich", "CRM"]
    assert validate_graph(g).is_valid


# --- New node kinds: agent / tool / trigger ----------------------------------


def test_agent_node_becomes_actor_via_actor_name_convention() -> None:
    """An `agent` node IS an AI/LLM agent and maps to an actor using the same
    "<label> Agent" convention as a step: "Research" -> "Research Agent", but a
    label already ending in "agent" is left untouched (reusing _actor_name)."""
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n1", "kind": "agent", "label": "Research"},
                {"id": "n2", "kind": "agent", "label": "Summary Agent"},
            ],
            "edges": [{"id": "e1", "source": "n1", "target": "n2"}],
        }
    )
    result = DeterministicInterpreter().interpret(diagram, "Research a topic.")
    g = result.graph
    names = [a.name for a in g.actors]
    # "<label> Agent" convention applied; an "...Agent" label is not doubled.
    assert names == ["Research Agent", "Summary Agent"]
    assert "Summary Agent Agent" not in names
    # Agents join dependencies like steps.
    assert ("Research Agent", "Summary Agent") in [
        (d.from_, d.to) for d in g.dependencies
    ]
    # Each agent carries a traceability ref back to its node.
    assert any(
        r.diagram_node_id == "n1" and r.element == "Research Agent"
        for r in g.source_refs
    )
    assert validate_graph(g).is_valid


def test_tool_node_becomes_actor_with_label_as_is() -> None:
    """A `tool` node (a function/tool an agent calls) maps to an actor whose name
    is the label VERBATIM — no "Agent" suffix — like a `system`. It participates
    in dependencies like a step."""
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n1", "kind": "agent", "label": "Research"},
                {"id": "n2", "kind": "tool", "label": "web_search"},
            ],
            "edges": [{"id": "e1", "source": "n1", "target": "n2"}],
        }
    )
    result = DeterministicInterpreter().interpret(diagram, "Search the web.")
    g = result.graph
    names = [a.name for a in g.actors]
    # Label used as-is (no "Agent" suffix).
    assert "web_search" in names
    assert "web_search Agent" not in names
    # The tool joins dependencies like any participant.
    assert ("Research Agent", "web_search") in [(d.from_, d.to) for d in g.dependencies]
    # It carries a traceability ref back to its node.
    assert any(
        r.diagram_node_id == "n2" and r.element == "web_search"
        for r in g.source_refs
    )
    assert validate_graph(g).is_valid


def test_trigger_node_is_not_an_actor_and_graph_stays_valid() -> None:
    """A `trigger` is the workflow's initiator: a start-like marker. It is NEVER
    an actor, never a dependency endpoint, and is excluded from workflow_steps.
    The resulting graph must pass blocking validation."""
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n0", "kind": "trigger", "label": "New Email"},
                {"id": "n1", "kind": "agent", "label": "Classify"},
            ],
            "edges": [{"id": "e1", "source": "n0", "target": "n1"}],
        }
    )
    result = DeterministicInterpreter().interpret(diagram, "Classify the email.")
    g = result.graph
    names = [a.name for a in g.actors]
    # The trigger is not an actor under any spelling.
    assert "New Email" not in names
    assert "New Email Agent" not in names
    assert names == ["Classify Agent"]
    # The trigger label is excluded from workflow_steps (it is a marker).
    assert "New Email" not in g.workflow_steps
    assert g.workflow_steps == ["Classify"]
    # The edge from a trigger into the agent yields no (dangling) dependency.
    assert g.dependencies == []
    # Critically: must pass blocking validation (no dangling endpoints).
    assert validate_graph(g).is_valid


def test_trigger_agent_tool_end_chain_is_valid() -> None:
    """A diagram exercising trigger -> agent -> tool -> end at once produces a
    valid graph: the agent and tool are actors (with the right naming), the
    trigger and end are markers (not actors, not steps)."""
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n0", "kind": "trigger", "label": "Schedule"},
                {"id": "n1", "kind": "agent", "label": "Summarize"},
                {"id": "n2", "kind": "tool", "label": "send_email"},
                {"id": "n3", "kind": "end", "label": "End"},
            ],
            "edges": [
                {"id": "e1", "source": "n0", "target": "n1"},
                {"id": "e2", "source": "n1", "target": "n2"},
                {"id": "e3", "source": "n2", "target": "n3"},
            ],
        }
    )
    result = DeterministicInterpreter().interpret(diagram, "Summarize and email.")
    g = result.graph
    names = [a.name for a in g.actors]
    # agent -> "<label> Agent"; tool -> label as-is; trigger/end -> not actors.
    assert names == ["Summarize Agent", "send_email"]
    assert "Schedule" not in names and "End" not in names
    # Only the agent->tool edge becomes a dependency; trigger/end edges do not.
    assert [(d.from_, d.to) for d in g.dependencies] == [
        ("Summarize Agent", "send_email")
    ]
    # Markers (trigger/end) excluded from workflow_steps; the tool remains.
    assert g.workflow_steps == ["Summarize", "send_email"]
    assert validate_graph(g).is_valid
