"""Model contract tests (backend-plan.md §9.5).

- Every example JSON round-trips through IntentGraphV0 (parse -> dump -> parse)
  unchanged.
- ``extra="forbid"`` rejects an unknown request key.
- ``Dependency`` serializes ``from_`` as the wire key ``"from"``.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.models import (
    Dependency,
    IntentGraphV0,
    InterpretDiagramRequest,
)
from tests.conftest import EXAMPLE_GRAPH_FIXTURES, load_fixture


@pytest.mark.parametrize("fixture_name", EXAMPLE_GRAPH_FIXTURES)
def test_example_graph_validates(fixture_name: str) -> None:
    """Each docs/examples.md graph is valid against the ONE IntentGraphV0
    schema, despite the examples being deliberately non-uniform."""
    raw = load_fixture(fixture_name)
    graph = IntentGraphV0.model_validate(raw)
    assert graph.goal == raw["goal"]
    assert graph.version == "v0"


@pytest.mark.parametrize("fixture_name", EXAMPLE_GRAPH_FIXTURES)
def test_example_graph_round_trips(fixture_name: str) -> None:
    """parse -> dump(by_alias) -> parse is a fixed point, and the dumped form
    re-merges onto the original input (input is a subset; defaults fill in)."""
    raw = load_fixture(fixture_name)
    graph = IntentGraphV0.model_validate(raw)
    dumped = graph.model_dump(by_alias=True, exclude_none=True)

    # Every key the example provided survives serialization with equal value.
    for key, value in raw.items():
        assert dumped[key] == value, f"{key} did not round-trip"

    # And re-parsing the dump yields an equal model.
    assert IntentGraphV0.model_validate(dumped) == graph


def test_dependency_serializes_from_as_wire_key() -> None:
    """The one unavoidable alias: ``from_`` <-> ``"from"`` (Python keyword)."""
    dep = Dependency(from_="A", to="B")
    dumped = dep.model_dump(by_alias=True)
    assert dumped == {"from": "A", "to": "B"}
    # And it parses back from the wire key.
    assert Dependency.model_validate({"from": "A", "to": "B"}) == dep


def test_intent_graph_rejects_unknown_top_level_key() -> None:
    """``extra="forbid"`` catches a misspelled/unknown key rather than silently
    swallowing it into ``extra`` (backend-plan §3.2)."""
    with pytest.raises(ValidationError):
        IntentGraphV0.model_validate({"goal": "X", "actorz": []})


def test_extra_escape_hatch_is_explicit_dict() -> None:
    """``extra`` is a deliberately-populated dict, distinct from ``model_extra``;
    it round-trips as ordinary data."""
    graph = IntentGraphV0.model_validate(
        {"goal": "X", "extra": {"experimental_flag": True}}
    )
    assert graph.extra == {"experimental_flag": True}
    assert graph.model_dump()["extra"] == {"experimental_flag": True}


def test_interpret_request_rejects_empty_diagram() -> None:
    """Empty diagram fails the request-layer min-node rule (-> 422 later)."""
    with pytest.raises(ValidationError):
        InterpretDiagramRequest.model_validate(
            {"diagram": {"nodes": [], "edges": []}, "description": "x"}
        )


def test_interpret_request_rejects_empty_description() -> None:
    with pytest.raises(ValidationError):
        InterpretDiagramRequest.model_validate(
            {
                "diagram": {
                    "nodes": [{"id": "n1", "kind": "step", "label": "A"}],
                    "edges": [],
                },
                "description": "   ",
            }
        )
