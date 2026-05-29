"""Application error hierarchy + stable error codes (backend-plan.md §4.3, §9.2).

Services raise ``AppError`` subclasses — never bare ``HTTPException`` — so they
stay framework-light and unit-testable. The exception handlers in main.py
serialize any ``AppError`` into the single ``ApiErrorResponse`` envelope the
frontend codes against (frontend-plan §6.4).

The ``code`` strings are the machine-readable, stable contract the frontend can
branch on; they are enumerated here once and nowhere else.
"""

from __future__ import annotations

from app.models.intent_graph import JsonValue


class ErrorCode:
    """The stable ``code`` values (backend-plan §4.3). String constants rather
    than an Enum so they serialize as plain strings and read cleanly at raise
    sites."""

    VALIDATION_ERROR = "validation_error"
    DIAGRAM_INVALID = "diagram_invalid"
    INTENT_GRAPH_INVALID = "intent_graph_invalid"
    INTERPRETATION_FAILED = "interpretation_failed"
    PROMPT_GENERATION_FAILED = "prompt_generation_failed"
    INTERNAL_ERROR = "internal_error"


class AppError(Exception):
    """Base for every expected, client-facing failure.

    Carries the HTTP status and the machine-readable ``code`` so one handler can
    serialize all of them identically. ``details`` is optional, client-safe
    structured context only (no internals — org guardrail).
    """

    code: str = ErrorCode.INTERNAL_ERROR
    http_status: int = 500

    def __init__(self, message: str, *, details: JsonValue | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class DiagramInvalidError(AppError):
    """Diagram is structurally unusable for interpretation (e.g. zero nodes
    survived, all edges dangling)."""

    code = ErrorCode.DIAGRAM_INVALID
    http_status = 409


class IntentGraphInvalidError(AppError):
    """``generate-prompt`` received a graph failing cross-field rules
    (backend-plan §6.3)."""

    code = ErrorCode.INTENT_GRAPH_INVALID
    http_status = 409


class InterpretationFailedError(AppError):
    """Model-backed interpreter error (future). The deterministic stub never
    raises this; reserved so the seam is the right shape (backend-plan §6.4)."""

    code = ErrorCode.INTERPRETATION_FAILED
    http_status = 502


class PromptGenerationFailedError(AppError):
    """The deterministic generator hit an unexpected state. Defensive; should be
    impossible given a validated graph."""

    code = ErrorCode.PROMPT_GENERATION_FAILED
    http_status = 500
