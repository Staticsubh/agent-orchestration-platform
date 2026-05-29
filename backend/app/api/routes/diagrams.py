"""Diagram routes — interpret a diagram + description (backend-plan.md §4.1).

``POST /diagrams:interpret`` -> ``InterpretDiagramResponse``. The colon-verb
custom-method form is an action on a resource, not CRUD, so it fits better than
a fake REST noun (§4.1). FastAPI routes it as an ordinary literal path.

The handler depends on the interpreter via ``get_interpreter`` (FastAPI DI), so
swapping the deterministic interpreter for an LLM-backed one later is a config
change, never a change here (§6.1).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends

from app.models.api import InterpretDiagramRequest, InterpretDiagramResponse
from app.services.interpretation import IntentInterpreter, get_interpreter

logger = logging.getLogger("app.api.diagrams")

router = APIRouter(tags=["diagrams"])


@router.post("/diagrams:interpret", response_model=InterpretDiagramResponse)
def interpret_diagram(
    request: InterpretDiagramRequest,
    interpreter: IntentInterpreter = Depends(get_interpreter),
) -> InterpretDiagramResponse:
    """Interpret a drawn diagram + description into an Intent Graph.

    Request-shape failures (empty diagram/description, unknown keys) are caught
    by Pydantic and surface as ``422 validation_error`` via the handler in
    main.py. A model-backed interpreter could raise ``InterpretationFailedError``
    (-> 502); the deterministic default never does.
    """
    result = interpreter.interpret(request.diagram, request.description)

    # Structural metadata only — never raw content (PHI/secret guardrail, §9.3).
    logger.info(
        "interpreted diagram",
        extra={
            "event": "interpret",
            "n_nodes": len(request.diagram.nodes),
            "n_actors": len(result.graph.actors),
            "n_warnings": len(result.warnings),
            "graph_version": result.graph.version,
        },
    )

    return InterpretDiagramResponse(
        intent_graph=result.graph, warnings=result.warnings
    )
