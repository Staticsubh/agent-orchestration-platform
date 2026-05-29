"""Request/response envelopes + error shape (backend-plan.md §3.4, §3.5).

The backend counterpart of frontend-plan §6.4 / frontend types/api.ts. Thin
wrappers so the contract is explicit and versionable and so responses have room
to grow (e.g. add fields later) without changing the inner domain models.

Request models use ``extra="forbid"`` to reject unknown input keys with a clear
422 (no silent drift). Every non-2xx response is an ``ApiErrorResponse`` (§3.5),
produced by the exception handlers in main.py, so the client sees one error
shape everywhere.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, field_validator

from app.models.diagram import DiagramPayload
from app.models.intent_graph import IntentGraphV0, JsonValue
from app.models.prompt import WorkflowPrompt


class InterpretDiagramRequest(BaseModel):
    """``POST /diagrams:interpret`` body."""

    model_config = ConfigDict(extra="forbid")

    diagram: DiagramPayload
    description: str

    @field_validator("diagram")
    @classmethod
    def _at_least_one_node(cls, diagram: DiagramPayload) -> DiagramPayload:
        # Mirrors the frontend's `canInterpret` gate (frontend-plan §3.4).
        if len(diagram.nodes) < 1:
            raise ValueError("diagram must contain at least one node")
        return diagram

    @field_validator("description")
    @classmethod
    def _non_empty_description(cls, description: str) -> str:
        if not description or not description.strip():
            raise ValueError("description must not be empty")
        return description


class InterpretDiagramResponse(BaseModel):
    """``POST /diagrams:interpret`` success body."""

    model_config = ConfigDict(extra="forbid")

    intent_graph: IntentGraphV0
    # Non-blocking interpreter notes (e.g. "edge references unknown node").
    warnings: list[str] = []


class GeneratePromptRequest(BaseModel):
    """``POST /intent-graphs:generate-prompt`` body.

    Carries a FULL graph (possibly human-edited on the client). It is
    re-validated on entry (backend-plan §2, §6.3) — the backend must not assume
    the graph it receives is one it previously produced.
    """

    model_config = ConfigDict(extra="forbid")

    intent_graph: IntentGraphV0


class GeneratePromptResponse(BaseModel):
    """``POST /intent-graphs:generate-prompt`` success body."""

    model_config = ConfigDict(extra="forbid")

    prompt: WorkflowPrompt
    warnings: list[str] = []


class ApiErrorBody(BaseModel):
    """The one error shape for every non-2xx (matches frontend ApiError).

    ``details`` carries only client-actionable structural context (e.g. which
    node id was orphaned, or the Pydantic field-error list) — never internal or
    stack information (org PHI/secret guardrail).
    """

    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: JsonValue | None = None


class ApiErrorResponse(BaseModel):
    """Envelope wrapping ``ApiErrorBody`` under an ``error`` key."""

    model_config = ConfigDict(extra="forbid")

    error: ApiErrorBody
