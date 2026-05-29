"""IntentGraphV0 — the semantic source of truth (backend-plan.md §3.2).

This replaces the original ``IntentGraphPlaceholder``. Its field set is the
union of the keys actually used across the four examples in docs/examples.md,
plus a ``version`` discriminator and reserved traceability (``source_refs``).
It is the canonical answer to docs/intent-graph.md's "Draft IntentGraphV0" TODO
and to frontend-plan.md open question #1.

Conventions (backend-plan §3):
  - snake_case field names on the wire; the frontend's http.ts absorbs casing.
  - Every field any example omits is Optional with a default — the four
    canonical graphs are deliberately non-uniform, so only ``goal`` is required.
  - The one unavoidable alias is ``Dependency.from_`` -> ``"from"`` (Python
    keyword), which is about a keyword, not casing, so it does not contradict
    the "no aliasing" rule.

Cross-field validation rules (e.g. routing targets resolving to known actors)
live in services/interpretation/validation.py, not on these models, because
they are cross-field and belong to the interpretation/validation seam.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# A permissive JSON value type for the forward-compat ``extra`` escape hatch.
# Declared as a PEP 695 named recursive type alias (Python 3.12+) so Pydantic
# resolves the self-reference instead of recursing infinitely on build.
type JsonValue = (
    None | bool | int | float | str | list[JsonValue] | dict[str, JsonValue]
)


class SourceRef(BaseModel):
    """Traceability link: a graph element back to a diagram node/edge id.

    Reserved from day one because retrofitting traceability into rendered
    sections later is costly (backend-plan §3.2, frontend-plan §6.1). The
    deterministic interpreter populates it where the mapping is structural;
    everything else leaves it empty. Never required.
    """

    model_config = ConfigDict(extra="forbid")

    element: str
    diagram_node_id: str | None = None
    diagram_edge_id: str | None = None


class Actor(BaseModel):
    """A participant in the workflow (agent, system, or human role)."""

    model_config = ConfigDict(extra="forbid")

    name: str
    responsibility: str | None = None
    source_ref: str | None = None


class Dependency(BaseModel):
    """A directional ordering/data-flow dependency between two actors.

    ``from_`` serializes as ``"from"`` (Python keyword). ``populate_by_name``
    lets it be constructed in Python as ``Dependency(from_=...)`` or parsed
    from the wire key ``"from"``.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_: str = Field(serialization_alias="from", validation_alias="from")
    to: str


class RoutingRule(BaseModel):
    """A conditional routing decision (branch point)."""

    model_config = ConfigDict(extra="forbid")

    condition: str
    target: str


class HumanCheckpoint(BaseModel):
    """A point where a human must review or approve."""

    model_config = ConfigDict(extra="forbid")

    stage: str
    note: str | None = None


class OutputSpec(BaseModel):
    """The workflow's terminal output description."""

    model_config = ConfigDict(extra="forbid")

    type: str
    notes: str | None = None


class IntentGraphV0(BaseModel):
    """Intent Graph, version 0.

    Discriminated by ``version`` so a future ``IntentGraphV1`` can be added as a
    discriminated union without breaking v0 clients. Collections default to
    ``[]`` and scalars to ``None`` so a graph carrying only ``goal`` is valid;
    the renderer skips empty sections (frontend-plan §6.1). This is what keeps
    the four non-uniform examples all valid against ONE schema.
    """

    model_config = ConfigDict(extra="forbid")

    version: Literal["v0"] = "v0"
    goal: str
    actors: list[Actor] = []
    dependencies: list[Dependency] = []
    rules: list[str] = []
    routing_rules: list[RoutingRule] = []
    constraints: list[str] = []
    human_checkpoints: list[HumanCheckpoint] = []
    workflow_steps: list[str] = []
    output: OutputSpec | None = None
    schedule: str | None = None
    source_refs: list[SourceRef] = []
    # Forward-compat escape hatch. Populated *deliberately* by an interpreter
    # (never by Pydantic ``model_extra``), so it round-trips predictably and
    # never silently swallows a misspelled known field — unknown top-level keys
    # are still rejected by ``extra="forbid"``.
    extra: dict[str, JsonValue] = {}
