"""Cross-field validation tests (backend-plan.md §6.3).

Covers each blocking and advisory rule. Pure — no TestClient, no network, no DB.
"""

from __future__ import annotations

import pytest

from app.models.intent_graph import (
    Actor,
    Dependency,
    HumanCheckpoint,
    IntentGraphV0,
    RoutingRule,
)
from app.services.interpretation import validate_graph
from tests.conftest import EXAMPLE_GRAPH_FIXTURES, load_fixture


@pytest.mark.parametrize("fixture_name", EXAMPLE_GRAPH_FIXTURES)
def test_example_graphs_are_valid(fixture_name: str) -> None:
    """All four canonical example graphs pass blocking validation."""
    graph = IntentGraphV0.model_validate(load_fixture(fixture_name))
    result = validate_graph(graph)
    assert result.is_valid, result.blocking


# --- Blocking rules ----------------------------------------------------------


def test_blocks_when_no_actors_and_no_steps() -> None:
    result = validate_graph(IntentGraphV0(goal="X"))
    assert not result.is_valid
    assert any("at least one actor" in b for b in result.blocking)


def test_blocks_routing_target_that_does_not_resolve() -> None:
    graph = IntentGraphV0(
        goal="X",
        actors=[Actor(name="Classifier")],
        routing_rules=[RoutingRule(condition="billing", target="Nonexistent")],
    )
    result = validate_graph(graph)
    assert not result.is_valid
    assert any("Nonexistent" in b for b in result.blocking)


def test_routing_target_resolving_to_actor_is_valid() -> None:
    graph = IntentGraphV0(
        goal="X",
        actors=[Actor(name="Classifier"), Actor(name="Billing Agent")],
        routing_rules=[RoutingRule(condition="billing", target="Billing Agent")],
    )
    assert validate_graph(graph).is_valid


def test_blocks_dependency_endpoint_that_does_not_resolve() -> None:
    graph = IntentGraphV0(
        goal="X",
        actors=[Actor(name="A")],
        dependencies=[Dependency(from_="A", to="Ghost")],
    )
    result = validate_graph(graph)
    assert not result.is_valid
    assert any("Ghost" in b for b in result.blocking)


def test_dependency_resolving_to_workflow_step_is_valid() -> None:
    """A dependency endpoint may resolve to a workflow_step, not only an actor."""
    graph = IntentGraphV0(
        goal="X",
        workflow_steps=["Upload", "Review"],
        dependencies=[Dependency(from_="Upload", to="Review")],
    )
    assert validate_graph(graph).is_valid


# --- Advisory rules ----------------------------------------------------------


def test_advisory_duplicate_actor_name() -> None:
    graph = IntentGraphV0(
        goal="X", actors=[Actor(name="A"), Actor(name="A")]
    )
    result = validate_graph(graph)
    assert result.is_valid  # advisory does not block
    assert any("duplicate actor" in a for a in result.advisory)


def test_advisory_human_checkpoint_not_in_steps() -> None:
    graph = IntentGraphV0(
        goal="X",
        workflow_steps=["Upload", "Review"],
        human_checkpoints=[HumanCheckpoint(stage="Approval")],
    )
    result = validate_graph(graph)
    assert result.is_valid
    assert any("Approval" in a for a in result.advisory)
