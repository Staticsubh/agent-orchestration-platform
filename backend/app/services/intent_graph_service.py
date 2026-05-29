"""Thin facade over the interpretation seam (backend-plan.md §5).

This module pre-existed in the scaffold as a placeholder. It now delegates to
``app.services.interpretation`` so existing import paths keep working while the
real logic lives in the interpretation package (one public entry point per
seam). No business logic lives here — it only wires the interpreter to the
domain models.
"""

from __future__ import annotations

from app.models.diagram import DiagramPayload
from app.services.interpretation import InterpretationResult, get_interpreter


def interpret_diagram(
    diagram: DiagramPayload, description: str
) -> InterpretationResult:
    """Interpret a diagram + description into an Intent Graph (+ warnings).

    Selects the configured interpreter (deterministic by default, §6.1) and
    returns its result unchanged.
    """
    interpreter = get_interpreter()
    return interpreter.interpret(diagram, description)
