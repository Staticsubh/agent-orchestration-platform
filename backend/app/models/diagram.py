"""Diagram input payload models (backend-plan.md §3.1).

The backend mirror of the frontend's `DiagramPayload` (frontend types/diagram.ts).
This is *input*, not the semantic source of truth — the Intent Graph is
(CLAUDE.md). View concerns (positions, dimensions, selection) are intentionally
absent: the backend interprets meaning, not layout. If layout hints are ever
needed they belong in a separate optional ``layout`` field, never mixed into
semantic node data.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, field_validator


class DiagramNodeKind(StrEnum):
    """MVP node taxonomy; mirrors the frontend node kinds (frontend-plan §4.2).

    | kind     | purpose                          | maps toward                  |
    |----------|----------------------------------|------------------------------|
    | step     | a unit of work / responsibility  | actor ("<label> Agent")      |
    | decision | a branch / routing point         | routing_rules                |
    | human    | a human review / approval        | human_checkpoints + actor    |
    | system   | an external system / tool used   | actor (label as-is, no       |
    |          |                                  | "Agent" suffix)              |
    | data     | an input/output data artifact    | output (if terminal) else a  |
    |          |                                  | workflow step (not an actor) |
    | start    | a start marker                   | nothing (anchors ordering    |
    |          |                                  | only; never an actor)        |
    | end      | an end marker                    | nothing (anchors ordering    |
    |          |                                  | only; never an actor)        |
    | agent    | an AI/LLM agent                  | actor ("<label> Agent"; same |
    |          |                                  | as step — label becomes the  |
    |          |                                  | actor name, kept distinct    |
    |          |                                  | for semantic clarity)        |
    | tool     | a function/tool an agent calls   | actor (label as-is, no       |
    |          |                                  | "Agent" suffix; like system) |
    | trigger  | the workflow's initiator        | nothing (start-like marker;  |
    |          |                                  | anchors ordering only; never |
    |          |                                  | an actor. A schedule cue in  |
    |          |                                  | the description is handled   |
    |          |                                  | by schedule parsing, not     |
    |          |                                  | duplicated here)             |

    The kind list MUST stay in sync with the frontend ``DiagramNodeKind`` union
    (frontend/src/types/diagram.ts). See deterministic.py for the exact mapping.
    """

    STEP = "step"
    DECISION = "decision"
    HUMAN = "human"
    SYSTEM = "system"
    DATA = "data"
    START = "start"
    END = "end"
    AGENT = "agent"
    TOOL = "tool"
    TRIGGER = "trigger"


class DiagramNode(BaseModel):
    """A single semantic node. ``id`` is the stable client id used as a
    source-ref target so produced graph elements can be traced back here."""

    model_config = ConfigDict(extra="forbid")

    id: str
    kind: DiagramNodeKind
    label: str
    notes: str | None = None

    @field_validator("id", "label")
    @classmethod
    def _non_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("must not be empty")
        return value


class DiagramEdge(BaseModel):
    """A directional connection. ``source``/``target`` reference DiagramNode.id;
    cross-field resolution (that they point at real nodes) is enforced by the
    interpretation service, not here (backend-plan §6.3), so a dangling edge is
    a warning, not a hard parse error."""

    model_config = ConfigDict(extra="forbid")

    id: str
    source: str
    target: str
    label: str | None = None

    @field_validator("id", "source", "target")
    @classmethod
    def _non_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("must not be empty")
        return value


class DiagramPayload(BaseModel):
    """The serialized, framework-neutral diagram. ``nodes`` min-length is
    enforced at the request layer (backend-plan §3.4), not here, so the model
    stays a pure container."""

    model_config = ConfigDict(extra="forbid")

    nodes: list[DiagramNode] = []
    edges: list[DiagramEdge] = []
