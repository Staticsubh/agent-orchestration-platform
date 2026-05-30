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

    "deterministic" (default) returns the rule-based interpreter. "openai"
    returns the LLM-backed ``OpenAiInterpreter`` — flag-gated and OFF by
    default, gated behind the project's PHI prerequisite (§6.4); see that
    module's docstring. Any unrecognized mode falls back to deterministic
    rather than failing, so a misconfiguration can never take the route down.

    Note: constructing ``OpenAiInterpreter`` does NOT import ``openai`` or
    require a key (both are deferred to call time), so selecting it is safe even
    when the package or key is absent — it simply falls back at ``interpret``.
    """
    if settings.interpreter_mode == "openai":
        # Imported here (not at module top) so the openai dependency stays lazy:
        # importing this package must not import the openai SDK.
        from .openai_interpreter import OpenAiInterpreter

        return OpenAiInterpreter()
    return DeterministicInterpreter()
