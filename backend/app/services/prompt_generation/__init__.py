"""Prompt generation service (backend-plan.md §7).

One public entry point — ``generate_prompt`` — so callers import
``from app.services.prompt_generation import generate_prompt`` and never reach
into the internal ``generator``/``sections``/``openai_generator`` modules.

``generate_prompt`` is a thin SELECTOR over two implementations, chosen by
``settings.prompt_mode``:
  - "deterministic" (default): the rule-based, fully traceable generator
    (``generator.py``) — unchanged, and what every existing caller/test relies
    on. Runs with no key and no network.
  - "openai": the flag-gated LLM generator (``openai_generator.py``), OFF by
    default and gated behind the PHI prerequisite (§6.4). It falls back to the
    deterministic generator on any failure, so the public contract (always
    returns a valid ``WorkflowPrompt``) is preserved either way.

Selecting in ``__init__`` keeps ``generator.py`` (the deterministic path)
completely untouched.
"""

from __future__ import annotations

from app.core.config import settings
from app.models.intent_graph import IntentGraphV0
from app.models.prompt import WorkflowPrompt

from .generator import generate_prompt as generate_prompt_deterministic

__all__ = ["generate_prompt", "generate_prompt_deterministic"]


def generate_prompt(graph: IntentGraphV0) -> WorkflowPrompt:
    """Render an Intent Graph into a workflow prompt, per ``prompt_mode``.

    Defaults to the deterministic generator; uses the OpenAI generator only when
    ``settings.prompt_mode == "openai"``. The deterministic path is the import
    default and what callers get with zero configuration.
    """
    if settings.prompt_mode == "openai":
        # Imported here (not at module top) so the openai dependency stays lazy:
        # importing this package must not import the openai SDK.
        from .openai_generator import generate_prompt_openai

        return generate_prompt_openai(graph)
    return generate_prompt_deterministic(graph)
