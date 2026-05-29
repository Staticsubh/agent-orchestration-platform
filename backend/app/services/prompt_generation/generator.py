"""Deterministic prompt assembly (backend-plan.md §7).

This is the ``IntentGraphV0 -> WorkflowPrompt`` seam, and it stays fully
deterministic and rule-based (§7.4): generating the prompt from the graph by
fixed rules is exactly what makes prompts specific, structured, and explainable
(docs/mvp.md Phase 2), and lets each section be traced back to graph elements.
An LLM rewrite here would forfeit traceability, testability, and determinism.

The generator runs an ordered list of pure section builders (``sections.py``),
drops the ones that return ``None``, joins the rest into ``text``, and keeps the
``PromptSection`` list for the structured/traceable response. ``text`` is
assembled *from* ``sections``, never independently, so the copyable prompt and
the structured breakdown can never disagree (§3.3).
"""

from __future__ import annotations

from collections.abc import Callable

from app.core.errors import PromptGenerationFailedError
from app.models.intent_graph import IntentGraphV0
from app.models.prompt import PromptSection, WorkflowPrompt

from . import sections

# The ordered builders (backend-plan §7.1 table). Reads as a table of contents;
# section presence is driven by graph content, mirroring the section-driven
# frontend renderer (frontend-plan §6.1).
SECTION_BUILDERS: list[Callable[[IntentGraphV0], PromptSection | None]] = [
    sections.build_objective,
    sections.build_roles,
    sections.build_execution_order,
    sections.build_routing_rules,
    sections.build_business_rules,
    sections.build_constraints,
    sections.build_human_checkpoints,
    sections.build_output_requirements,
]


def generate_prompt(graph: IntentGraphV0) -> WorkflowPrompt:
    """Render an Intent Graph into a deterministic, traceable workflow prompt.

    Assumes the graph has already passed blocking validation (the route layer
    calls validation first, backend-plan §6.3). The ``goal``-required invariant
    means at least the Objective section is always produced; an empty result
    would indicate a contract violation and raises defensively.
    """
    built = [builder(graph) for builder in SECTION_BUILDERS]
    emitted = [section for section in built if section is not None]

    if not emitted:
        # Defensive: a validated graph always has a goal -> an Objective section.
        raise PromptGenerationFailedError(
            "prompt generation produced no sections from the graph"
        )

    text = "\n\n".join(f"{section.title}\n{section.body}" for section in emitted)
    return WorkflowPrompt(text=text, sections=emitted)
