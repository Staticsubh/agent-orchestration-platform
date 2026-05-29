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
