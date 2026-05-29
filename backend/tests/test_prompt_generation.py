"""Prompt generation tests (backend-plan.md §7.3).

The acceptance bar: feeding each example's Expected Intent Graph produces a
prompt whose sections, ordering, and key tokens match that example's Expected
Prompt. Exact prose is NOT asserted (a deterministic template cannot reproduce
hand-written prose verbatim — the same pragmatic bar as §6.2); section presence,
order, and the salient tokens are.
"""

from __future__ import annotations

import pytest

from app.models.intent_graph import IntentGraphV0
from app.services.prompt_generation import generate_prompt
from tests.conftest import EXAMPLE_GRAPH_FIXTURES, load_fixture


def _graph(fixture_name: str) -> IntentGraphV0:
    return IntentGraphV0.model_validate(load_fixture(fixture_name))


def _titles(fixture_name: str) -> list[str]:
    prompt = generate_prompt(_graph(fixture_name))
    return [section.title for section in prompt.sections]


# --- Determinism (the property the whole fixture-test strategy rests on) -----


@pytest.mark.parametrize("fixture_name", EXAMPLE_GRAPH_FIXTURES)
def test_generation_is_deterministic(fixture_name: str) -> None:
    """Same graph in -> byte-identical prompt out."""
    graph = _graph(fixture_name)
    first = generate_prompt(graph)
    second = generate_prompt(graph)
    assert first.text == second.text
    assert first.model_dump() == second.model_dump()


@pytest.mark.parametrize("fixture_name", EXAMPLE_GRAPH_FIXTURES)
def test_text_is_assembled_from_sections(fixture_name: str) -> None:
    """``text`` is built from ``sections`` and never disagrees with them."""
    prompt = generate_prompt(_graph(fixture_name))
    expected = "\n\n".join(f"{s.title}\n{s.body}" for s in prompt.sections)
    assert prompt.text == expected


@pytest.mark.parametrize("fixture_name", EXAMPLE_GRAPH_FIXTURES)
def test_every_section_is_traceable(fixture_name: str) -> None:
    """Every emitted section carries at least one source_ref (§7.2)."""
    prompt = generate_prompt(_graph(fixture_name))
    assert prompt.sections  # non-empty
    for section in prompt.sections:
        assert section.source_refs, f"{section.title} has no source_refs"


# --- Section presence & ordering, per example --------------------------------


def test_objective_section_always_present() -> None:
    for fixture_name in EXAMPLE_GRAPH_FIXTURES:
        assert _titles(fixture_name)[0] == "Objective"


def test_example_01_sections_and_tokens() -> None:
    """Competitor Monitoring: objective(+schedule), roles, order, rules."""
    prompt = generate_prompt(_graph("example_01_competitor_monitoring"))
    titles = [s.title for s in prompt.sections]
    assert titles == [
        "Objective",
        "Roles and Responsibilities",
        "Execution Order",
        "Business Rules",
    ]
    text = prompt.text
    assert "Competitor Monitoring" in text
    assert "daily" in text  # schedule folded into objective
    assert "Research Agent" in text
    assert "Collect competitor pricing" in text
    assert "price_change > 10%" in text
    assert "Research Agent → Validation Agent" in text  # dependency ordering


def test_example_02_sections_and_tokens() -> None:
    """Support Routing: objective, roles, routing rules, constraints. No order
    section (no dependencies / workflow_steps)."""
    prompt = generate_prompt(_graph("example_02_support_routing"))
    titles = [s.title for s in prompt.sections]
    assert titles == [
        "Objective",
        "Roles and Responsibilities",
        "Routing Rules",
        "Constraints",
    ]
    text = prompt.text
    assert "Customer Support Routing" in text
    assert "Classification Agent" in text
    assert "route to Billing Agent" in text
    assert "route to Technical Agent" in text
    assert "urgent_requests_prioritized" in text


def test_example_03_sections_and_tokens() -> None:
    """Compliance Review: objective, roles, execution order (from
    workflow_steps), human checkpoints."""
    prompt = generate_prompt(_graph("example_03_compliance_review"))
    titles = [s.title for s in prompt.sections]
    assert titles == [
        "Objective",
        "Roles and Responsibilities",
        "Execution Order",
        "Human Review Checkpoints",
    ]
    text = prompt.text
    assert "Compliance Review" in text
    assert "Human Approver" in text
    # Execution order derived from workflow_steps.
    assert "Document Upload → Review → Approval" in text
    assert "Approval" in text


def test_example_04_sections_and_tokens() -> None:
    """Research Reporting: objective, roles, output requirements. No order
    section (graph has neither dependencies nor workflow_steps)."""
    prompt = generate_prompt(_graph("example_04_research_reporting"))
    titles = [s.title for s in prompt.sections]
    assert titles == [
        "Objective",
        "Roles and Responsibilities",
        "Output Requirements",
    ]
    text = prompt.text
    assert "Industry Research Reporting" in text
    assert "Fact Checking Agent" in text
    assert "Executive Summary" in text


def test_absent_sections_are_skipped() -> None:
    """A minimal graph (only goal) yields only the Objective section."""
    prompt = generate_prompt(IntentGraphV0(goal="Bare Goal"))
    assert [s.title for s in prompt.sections] == ["Objective"]
    assert prompt.text == "Objective\nCreate a workflow for: Bare Goal."
