"""Pydantic models for API contracts and domain schemas (backend-plan.md §3).

Public names are re-exported here so callers import from ``app.models`` rather
than reaching into individual modules.
"""

from app.models.api import (
    ApiErrorBody,
    ApiErrorResponse,
    GeneratePromptRequest,
    GeneratePromptResponse,
    InterpretDiagramRequest,
    InterpretDiagramResponse,
)
from app.models.diagram import (
    DiagramEdge,
    DiagramNode,
    DiagramNodeKind,
    DiagramPayload,
)
from app.models.intent_graph import (
    Actor,
    Dependency,
    HumanCheckpoint,
    IntentGraphV0,
    JsonValue,
    OutputSpec,
    RoutingRule,
    SourceRef,
)
from app.models.prompt import PromptSection, WorkflowPrompt

__all__ = [
    # diagram
    "DiagramEdge",
    "DiagramNode",
    "DiagramNodeKind",
    "DiagramPayload",
    # intent graph
    "Actor",
    "Dependency",
    "HumanCheckpoint",
    "IntentGraphV0",
    "JsonValue",
    "OutputSpec",
    "RoutingRule",
    "SourceRef",
    # prompt
    "PromptSection",
    "WorkflowPrompt",
    # api envelopes
    "ApiErrorBody",
    "ApiErrorResponse",
    "GeneratePromptRequest",
    "GeneratePromptResponse",
    "InterpretDiagramRequest",
    "InterpretDiagramResponse",
]
