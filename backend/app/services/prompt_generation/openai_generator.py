"""OpenAI-backed prompt generation (backend-plan.md §7.4) — flag-gated, OFF by default.

The LLM sibling of the deterministic generator (``generator.py``), selected only
when ``settings.prompt_mode == "openai"``. It takes an already-validated
``IntentGraphV0`` and asks an LLM for a polished workflow prompt, validating the
result back into the EXACT ``WorkflowPrompt`` model so downstream consumers see
no difference in shape.

PHI / DATA-EGRESS WARNING
-------------------------
Enabling this path sends the Intent Graph (derived from the user's workflow) to
an external LLM provider (OpenAI) — outbound egress of potentially sensitive
content. It is gated behind the project's PHI prerequisite (CLAUDE.md;
docs/backend-plan.md §6.4) and the athenahealth PHI guidance
(http://go/claude-phi-guidelines), and MUST be reviewed before being enabled in
any shared/non-local environment. The deterministic generator (rule-based,
fully traceable) stays the default so prompts are produced with no key, no
network, and no egress.

Design choices (mirroring openai_interpreter.py)
------------------------------------------------
- ``openai`` is imported LAZILY at call time, so this module imports without the
  package and deterministic-only runs never touch it.
- The API key is read ONLY from ``settings.openai_api_key`` (``OPENAI_API_KEY``);
  never hardcoded or logged.
- Failure policy is FALLBACK-TO-DETERMINISTIC: a missing key/package, a network
  error, a parse error, or a validation error falls back to the deterministic
  generator rather than failing the request. Determinism/traceability are
  forfeited only on the LLM path and only when it succeeds; otherwise the
  rule-based prompt is returned.
"""

from __future__ import annotations

import json
from typing import Any

from app.core.config import settings
from app.models.intent_graph import IntentGraphV0
from app.models.prompt import WorkflowPrompt

from .generator import generate_prompt as generate_prompt_deterministic

# System prompt — adapted from prompts/workflow-prompt-generation.md. Binds the
# LLM to the WorkflowPrompt wire shape so its output validates through the same
# Pydantic model the deterministic path emits.
_SYSTEM_PROMPT = """\
You turn an Intent Graph (the semantic source of truth for a business workflow) \
into a clear, professional workflow prompt for an agent system. Preserve the \
graph's meaning exactly; do not invent steps, roles, rules, or outputs that are \
not present, and do not assume any specific agent framework.

Return ONLY a single JSON object (no prose, no markdown fences) of the form:

{
  "text": "<the full prompt as plain text>",
  "sections": [{"title": "<section title>", "body": "<section body>"}]
}

Rules:
- "text" is REQUIRED and must read as the complete, copyable prompt.
- "sections" SHOULD break the same prompt into labeled parts (e.g. Objective, \
Roles and Responsibilities, Execution Order, Routing Rules, Business Rules, \
Constraints, Human Review Checkpoints, Output Requirements). Only include \
sections the graph actually supports.
- Keep "text" consistent with "sections". Do NOT add keys beyond those listed.\
"""


def _build_user_prompt(graph: IntentGraphV0) -> str:
    """Render the Intent Graph as the model-readable input block."""
    graph_json = json.dumps(graph.model_dump(by_alias=True), indent=2)
    return (
        f"Intent Graph (JSON):\n{graph_json}\n\n"
        "Produce the workflow prompt JSON now."
    )


def _get_client(client: Any | None) -> Any:
    """Return an OpenAI client: the injected one, or a lazily built real one.

    Raises ``RuntimeError`` when the key is missing or the ``openai`` package is
    not installed; the caller turns either into the documented fallback. The key
    is read from settings only and never logged.
    """
    if client is not None:
        return client
    if not settings.openai_api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set; the OpenAI prompt generator cannot run"
        )
    # Lazy import keeps the openai dependency optional at import time; ``openai``
    # is declared in pyproject and ships type info, so no ``type: ignore`` here.
    from openai import OpenAI

    return OpenAI(api_key=settings.openai_api_key)


def generate_prompt_openai(
    graph: IntentGraphV0, *, client: Any | None = None
) -> WorkflowPrompt:
    """Generate a workflow prompt via the LLM, falling back on any failure.

    ``client`` may be injected for testing; otherwise a real client is built
    lazily from the configured key. On a missing key/package, network error,
    parse error, or validation error, this falls back to the deterministic
    generator (the documented, safer policy) so callers always get a valid
    ``WorkflowPrompt``.
    """
    try:
        active = _get_client(client)
        completion = active.chat.completions.create(
            model=settings.openai_model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_prompt(graph)},
            ],
        )
        content = completion.choices[0].message.content
        if not content:
            raise ValueError("OpenAI returned an empty completion")
        data = json.loads(content)
        prompt = WorkflowPrompt.model_validate(data)
        if not prompt.text.strip():
            raise ValueError("OpenAI produced an empty prompt 'text'")
        return prompt
    except Exception:  # noqa: BLE001 — intentional catch-all fallback
        # Documented policy: degrade to the deterministic generator rather than
        # fail the request. (No warning channel exists on WorkflowPrompt, unlike
        # InterpretationResult, so the fallback is silent by contract.)
        return generate_prompt_deterministic(graph)
