"""Contract tests for POST /diagrams:interpret (backend-plan.md §9.5).

Happy path against the example inputs, plus the error matrix — each asserting
the single ``ApiErrorResponse`` shape and its ``code``.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import EXAMPLE_INPUTS

client = TestClient(app)


def _interpret_body(name: str) -> dict:
    diagram, description = EXAMPLE_INPUTS[name]()
    return {
        "diagram": diagram.model_dump(by_alias=True),
        "description": description,
    }


def test_interpret_happy_path_returns_graph() -> None:
    response = client.post(
        "/diagrams:interpret",
        json=_interpret_body("example_01_competitor_monitoring"),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["intent_graph"]["goal"]  # non-empty
    assert body["intent_graph"]["version"] == "v0"
    # Dependencies serialize with the wire key "from".
    deps = body["intent_graph"]["dependencies"]
    assert deps and "from" in deps[0] and "to" in deps[0]
    assert "warnings" in body


def test_interpret_all_examples_succeed() -> None:
    for name in EXAMPLE_INPUTS:
        response = client.post("/diagrams:interpret", json=_interpret_body(name))
        assert response.status_code == 200, (name, response.text)


def test_interpret_empty_diagram_is_422_validation_error() -> None:
    response = client.post(
        "/diagrams:interpret",
        json={"diagram": {"nodes": [], "edges": []}, "description": "x"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["details"]  # carries the field-error list


def test_interpret_empty_description_is_422() -> None:
    response = client.post(
        "/diagrams:interpret",
        json={
            "diagram": {
                "nodes": [{"id": "n1", "kind": "step", "label": "A"}],
                "edges": [],
            },
            "description": "   ",
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_interpret_unknown_key_is_422() -> None:
    """``extra="forbid"`` on the request model rejects unknown keys."""
    body = _interpret_body("example_01_competitor_monitoring")
    body["unexpected_field"] = True
    response = client.post("/diagrams:interpret", json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_interpret_malformed_node_kind_is_422() -> None:
    response = client.post(
        "/diagrams:interpret",
        json={
            "diagram": {
                "nodes": [{"id": "n1", "kind": "not-a-kind", "label": "A"}],
                "edges": [],
            },
            "description": "Do something.",
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_error_envelope_shape_is_consistent() -> None:
    """Every error body is exactly { error: { code, message, details? } }."""
    response = client.post(
        "/diagrams:interpret",
        json={"diagram": {"nodes": [], "edges": []}, "description": "x"},
    )
    body = response.json()
    assert set(body.keys()) == {"error"}
    assert set(body["error"].keys()) <= {"code", "message", "details"}
    assert isinstance(body["error"]["code"], str)
    assert isinstance(body["error"]["message"], str)
