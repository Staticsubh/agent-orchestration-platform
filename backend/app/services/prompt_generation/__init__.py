"""Prompt generation service (backend-plan.md §7).

One public entry point — ``generate_prompt`` — so callers import
``from app.services.prompt_generation import generate_prompt`` and never reach
into the internal ``generator``/``sections`` modules.
"""

from app.services.prompt_generation.generator import generate_prompt

__all__ = ["generate_prompt"]
