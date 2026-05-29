"""Contract tests for POST /intent-graphs:generate-prompt (backend-plan.md §9.5).

Happy path from the example graphs, plus the error matrix: an incoherent graph
-> 409 intent_graph_invalid; a malformed body -> 422 validation_error.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import EXAMPLE_GRAPH_FIXTURES, load_fixture

client = TestClient(app)


def _generate_body(fixture_name: str) -> dict:
    return {"intent_graph": load_fixture(fixture_name)}


def test_generate_happy_path_returns_prompt() -> None:
    response = client.post(
        "/intent-graphs:generate-prompt",
        json=_generate_body("example_01_competitor_monitoring"),
    )
    assert response.status_code == 200
    body = response.json()
    assert "Competitor Monitoring" in body["prompt"]["text"]
    assert body["prompt"]["sections"]  # structured breakdown present
    assert body["prompt"]["sections"][0]["title"] == "Objective"
    assert "warnings" in body


def test_generate_all_examples_succeed() -> None:
    for fixture_name in EXAMPLE_GRAPH_FIXTURES:
        response = client.post(
            "/intent-graphs:generate-prompt", json=_generate_body(fixture_name)
        )
        assert response.status_code == 200, (fixture_name, response.text)


def test_generate_full_loop_from_interpret_output() -> None:
    """A graph produced by /diagrams:interpret feeds straight back into
    /generate-prompt — the end-to-end MVP loop over HTTP."""
    from tests.conftest import EXAMPLE_INPUTS

    diagram, description = EXAMPLE_INPUTS["example_03_compliance_review"]()
    interpret = client.post(
        "/diagrams:interpret",
        json={
            "diagram": diagram.model_dump(by_alias=True),
            "description": description,
        },
    )
    assert interpret.status_code == 200
    graph = interpret.json()["intent_graph"]

    generate = client.post(
        "/intent-graphs:generate-prompt", json={"intent_graph": graph}
    )
    assert generate.status_code == 200
    assert generate.json()["prompt"]["text"]


def test_generate_incoherent_graph_is_409() -> None:
    """A well-formed but semantically invalid graph (routing target that does
    not resolve) -> 409 intent_graph_invalid, with the failing rules in details."""
    body = {
        "intent_graph": {
            "goal": "Routing",
            "actors": [{"name": "Classifier"}],
            "routing_rules": [{"condition": "billing", "target": "Ghost Agent"}],
        }
    }
    response = client.post("/intent-graphs:generate-prompt", json=body)
    assert response.status_code == 409
    err = response.json()["error"]
    assert err["code"] == "intent_graph_invalid"
    assert err["details"]  # the blocking rule list
    assert any("Ghost Agent" in d for d in err["details"])


def test_generate_graph_with_no_participants_is_409() -> None:
    """A graph with neither actors nor workflow steps cannot produce a
    meaningful prompt -> 409."""
    response = client.post(
        "/intent-graphs:generate-prompt", json={"intent_graph": {"goal": "X"}}
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "intent_graph_invalid"


def test_generate_missing_goal_is_422() -> None:
    """Missing the required ``goal`` is a schema error, not a coherence error."""
    response = client.post(
        "/intent-graphs:generate-prompt",
        json={"intent_graph": {"actors": [{"name": "A"}]}},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_generate_advisory_findings_become_warnings() -> None:
    """Duplicate actor names are advisory: 200 with a warning, not a 409."""
    body = {
        "intent_graph": {
            "goal": "Dup",
            "actors": [{"name": "A"}, {"name": "A"}],
        }
    }
    response = client.post("/intent-graphs:generate-prompt", json=body)
    assert response.status_code == 200
    assert any("duplicate actor" in w for w in response.json()["warnings"])
