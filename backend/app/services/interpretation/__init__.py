"""Interpretation service (backend-plan.md §6).

The ``diagram + description -> IntentGraphV0`` seam. Public surface:
  - ``get_interpreter()`` — factory returning the implementation chosen by
    ``settings.interpreter_mode`` ("deterministic" default | "llm" future).
  - ``InterpretationResult`` / ``IntentInterpreter`` — the interface (§6.1).
  - ``validate_graph`` / ``ValidationResult`` — cross-field rules (§6.3),
    re-used on entry to ``generate-prompt``.

Route handlers depend on ``get_interpreter()`` (via FastAPI DI), so swapping the
interpreter is a config change, never a code change at the call site.
"""

from __future__ import annotations

from app.core.config import settings

from .base import IntentInterpreter, InterpretationResult
from .deterministic import DeterministicInterpreter
from .validation import ValidationResult, validate_graph

__all__ = [
    "get_interpreter",
    "DeterministicInterpreter",
    "IntentInterpreter",
    "InterpretationResult",
    "ValidationResult",
    "validate_graph",
]


def get_interpreter() -> IntentInterpreter:
    """Return the interpreter selected by configuration.

    The "llm" mode is reserved (§6.4) and gated behind a hard PHI prerequisite;
    it is not built in the MVP, so any non-deterministic mode currently falls
    back to the deterministic interpreter rather than failing.
    """
    # TODO(phase: llm interpreter, §6.4): when interpreter_mode == "llm",
    # return LlmInterpreter() — only after the PHI review prerequisite is met.
    _ = settings.interpreter_mode  # read so the seam is wired; default applies
    return DeterministicInterpreter()
