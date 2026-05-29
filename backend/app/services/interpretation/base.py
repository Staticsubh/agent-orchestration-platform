"""The interpreter interface (backend-plan.md §6.1).

The ``diagram + description -> IntentGraphV0`` step is the riskiest part of the
product and the one place an LLM may eventually live. Isolating it behind a
one-method ``Protocol`` lets the deterministic implementation ship now and an
LLM-backed one drop in later (§6.4), selected by config — with no route or model
change. A Protocol (structural interface), not an ABC, keeps implementations
decoupled and trivially mockable in tests. This is a one-method interface, not a
plugin framework (CLAUDE.md).
"""

from __future__ import annotations

from typing import Protocol

from pydantic import BaseModel, ConfigDict

from app.models.diagram import DiagramPayload
from app.models.intent_graph import IntentGraphV0


class InterpretationResult(BaseModel):
    """What every interpreter returns: the graph plus non-blocking notes."""

    model_config = ConfigDict(extra="forbid")

    graph: IntentGraphV0
    warnings: list[str] = []


class IntentInterpreter(Protocol):
    """Structural interface for any diagram+description -> graph interpreter."""

    def interpret(
        self, diagram: DiagramPayload, description: str
    ) -> InterpretationResult: ...
