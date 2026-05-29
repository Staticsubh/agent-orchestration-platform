"""Shared test fixtures (backend-plan.md §5, §9.5).

``tests/fixtures/*.json`` holds the four ``Expected Intent Graph`` blocks from
docs/examples.md, in snake_case wire format — the canonical shared truth between
backend tests and the frontend mock (frontend-plan §7.2). This module loads them
and also transcribes each example's *diagram + description* (the interpreter
input) from docs/examples.md, since those are ASCII in the doc rather than JSON.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.models.diagram import DiagramPayload

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load one fixture JSON by filename (without the .json extension)."""
    return json.loads((FIXTURES_DIR / f"{name}.json").read_text())


# The four expected-graph fixture names, in example order.
EXAMPLE_GRAPH_FIXTURES = [
    "example_01_competitor_monitoring",
    "example_02_support_routing",
    "example_03_compliance_review",
    "example_04_research_reporting",
]


@pytest.fixture
def example_graphs() -> dict[str, dict]:
    """All four expected-graph fixtures, keyed by fixture name."""
    return {name: load_fixture(name) for name in EXAMPLE_GRAPH_FIXTURES}


# ---------------------------------------------------------------------------
# Example diagram + description inputs, transcribed from docs/examples.md.
# These are the *inputs* to the interpreter; the JSON fixtures are the expected
# *outputs*. Kept here (not as JSON) so they live beside the graphs they map to.
# ---------------------------------------------------------------------------


def _example_01_input() -> tuple[DiagramPayload, str]:
    # Research -> Validation -> Notification (linear).
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n1", "kind": "step", "label": "Research"},
                {"id": "n2", "kind": "step", "label": "Validation"},
                {"id": "n3", "kind": "step", "label": "Notification"},
            ],
            "edges": [
                {"id": "e1", "source": "n1", "target": "n2"},
                {"id": "e2", "source": "n2", "target": "n3"},
            ],
        }
    )
    description = (
        "Monitor competitor pricing daily. "
        "Validate extracted pricing before comparison. "
        "Notify the sales team if pricing changes exceed 10%."
    )
    return diagram, description


def _example_02_input() -> tuple[DiagramPayload, str]:
    # Classification decision branches to Billing / Technical.
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n1", "kind": "step", "label": "Customer Query"},
                {"id": "n2", "kind": "decision", "label": "Classification"},
                {"id": "n3", "kind": "step", "label": "Billing"},
                {"id": "n4", "kind": "step", "label": "Technical"},
            ],
            "edges": [
                {"id": "e1", "source": "n1", "target": "n2"},
                {"id": "e2", "source": "n2", "target": "n3", "label": "billing"},
                {"id": "e3", "source": "n2", "target": "n4", "label": "technical"},
            ],
        }
    )
    description = (
        "Incoming customer requests should be classified. "
        "Billing issues should be routed to finance. "
        "Technical issues should be routed to engineering. "
        "Urgent requests should receive higher priority."
    )
    return diagram, description


def _example_03_input() -> tuple[DiagramPayload, str]:
    # Document Upload -> Review -> Approval (human approval).
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n1", "kind": "step", "label": "Document Upload"},
                {"id": "n2", "kind": "step", "label": "Review"},
                {"id": "n3", "kind": "human", "label": "Approval"},
            ],
            "edges": [
                {"id": "e1", "source": "n1", "target": "n2"},
                {"id": "e2", "source": "n2", "target": "n3"},
            ],
        }
    )
    description = (
        "Uploaded compliance documents must be reviewed. "
        "Documents with issues should be flagged. "
        "Approved documents move to final approval. "
        "Human approval is required before completion."
    )
    return diagram, description


def _example_04_input() -> tuple[DiagramPayload, str]:
    # Research -> Fact Check -> Summary (linear, terminal output).
    diagram = DiagramPayload.model_validate(
        {
            "nodes": [
                {"id": "n1", "kind": "step", "label": "Research"},
                {"id": "n2", "kind": "step", "label": "Fact Check"},
                {"id": "n3", "kind": "step", "label": "Summary"},
            ],
            "edges": [
                {"id": "e1", "source": "n1", "target": "n2"},
                {"id": "e2", "source": "n2", "target": "n3"},
            ],
        }
    )
    description = (
        "Research industry trends. "
        "Validate findings against reliable sources. "
        "Generate an executive summary. "
        "The final output should be concise and business-focused."
    )
    return diagram, description


EXAMPLE_INPUTS = {
    "example_01_competitor_monitoring": _example_01_input,
    "example_02_support_routing": _example_02_input,
    "example_03_compliance_review": _example_03_input,
    "example_04_research_reporting": _example_04_input,
}


@pytest.fixture
def example_inputs() -> dict[str, tuple[DiagramPayload, str]]:
    """All four (diagram, description) interpreter inputs, keyed by name."""
    return {name: builder() for name, builder in EXAMPLE_INPUTS.items()}
