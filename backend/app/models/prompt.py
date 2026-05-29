"""Workflow prompt output models (backend-plan.md §3.3).

Mirrors frontend-plan §6.3 / frontend types/prompt.ts. Returns a copyable
``text`` AND a structured ``sections`` breakdown so the UI can show a plain
prompt now and section-anchored traceability later without a type change.

Unlike the frontend type (where ``sections`` is optional), the backend
deterministic generator ALWAYS populates ``sections`` — it builds ``text`` from
the sections (backend-plan §7), so emitting both is free and makes every prompt
traceable by construction. The frontend may ignore ``sections`` and render
``text`` only.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.models.intent_graph import SourceRef


class PromptSection(BaseModel):
    """One labeled chunk of a generated prompt, traceable to the graph."""

    model_config = ConfigDict(extra="forbid")

    title: str
    body: str
    source_refs: list[SourceRef] = []


class WorkflowPrompt(BaseModel):
    """A generated workflow prompt: a flat ``text`` plus its structured parts."""

    model_config = ConfigDict(extra="forbid")

    text: str
    sections: list[PromptSection] = []
