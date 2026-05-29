"""Intent-graph routes — generate a prompt (backend-plan.md §4.1, §6.3).

``POST /intent-graphs:generate-prompt`` -> ``GeneratePromptResponse``.

The graph in the request may have been human-edited on the client (the frontend
owns it between calls), so it is re-validated on entry (§2). Blocking validation
failures become ``409 intent_graph_invalid`` with the failing rules in
``details``; advisory findings ride along in the response ``warnings``. Prompt
generation itself is deterministic (§7).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter

from app.core.errors import IntentGraphInvalidError
from app.models.api import GeneratePromptRequest, GeneratePromptResponse
from app.models.intent_graph import JsonValue
from app.services.interpretation import validate_graph
from app.services.prompt_generation import generate_prompt

logger = logging.getLogger("app.api.intent_graphs")

router = APIRouter(tags=["intent-graphs"])


@router.post(
    "/intent-graphs:generate-prompt", response_model=GeneratePromptResponse
)
def generate_prompt_route(
    request: GeneratePromptRequest,
) -> GeneratePromptResponse:
    """Generate a workflow prompt from a (possibly edited) Intent Graph."""
    graph = request.intent_graph

    validation = validate_graph(graph)
    if not validation.is_valid:
        # 409: the JSON was well-formed but the graph is semantically incoherent
        # (distinct from a 422 malformed-body error, §4.2). The blocking rules
        # are surfaced as client-actionable details (a JSON list of strings).
        details: list[JsonValue] = list(validation.blocking)
        raise IntentGraphInvalidError(
            "intent graph failed validation",
            details=details,
        )

    prompt = generate_prompt(graph)

    logger.info(
        "generated prompt",
        extra={
            "event": "generate_prompt",
            "n_actors": len(graph.actors),
            "n_warnings": len(validation.advisory),
            "graph_version": graph.version,
        },
    )

    return GeneratePromptResponse(prompt=prompt, warnings=validation.advisory)
