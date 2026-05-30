"""OpenAI-backed interpreter (backend-plan.md §6.4) — flag-gated, OFF by default.

This is the LLM sibling of the deterministic interpreter (§6.2), selected only
when ``settings.interpreter_mode == "openai"``. It satisfies the same
``IntentInterpreter`` Protocol structurally, so swapping it in is a config
change, never a call-site change.

PHI / DATA-EGRESS WARNING
-------------------------
Enabling this path sends the user's diagram + business description to an
external LLM provider (OpenAI). That is outbound egress of potentially
sensitive workflow content and is gated behind the project's PHI prerequisite
(CLAUDE.md; docs/backend-plan.md §6.4) and the athenahealth PHI guidance
(http://go/claude-phi-guidelines). It MUST be reviewed before being enabled in
any shared/non-local environment. The deterministic interpreter remains the
default precisely so the product works with no key, no network, and no egress.

Design choices
--------------
- The ``openai`` SDK is imported LAZILY (inside the call), so this module
  imports cleanly even when the package is absent, and deterministic-only test
  runs never touch it.
- The API key is read ONLY from ``settings.openai_api_key`` (sourced from the
  ``OPENAI_API_KEY`` env var). It is never hardcoded, logged, or echoed.
- Failure policy is FALLBACK-TO-DETERMINISTIC (the safer default): on a missing
  key, a missing package, a network/API error, a JSON parse error, or a
  schema-validation error, we fall back to the deterministic interpreter and
  attach a non-blocking warning, rather than failing the request. The user
  still gets a valid, explainable graph. (Raising
  ``InterpretationFailedError`` -> 502 is the documented alternative; fallback
  is chosen so a misconfigured LLM never takes the product down.)
"""

from __future__ import annotations

import json
from typing import Any

from app.core.config import settings
from app.models.diagram import DiagramPayload
from app.models.intent_graph import IntentGraphV0

from .base import InterpretationResult
from .deterministic import DeterministicInterpreter
from .validation import validate_graph

# System prompt — adapted from prompts/intent-graph-extraction.md. Keeps the LLM
# bound to the EXACT IntentGraphV0 wire shape and forbids target-framework
# assumptions, so its output validates through the same Pydantic model the
# deterministic path produces.
_SYSTEM_PROMPT = """\
You convert a business-workflow diagram and its natural-language description \
into an Intent Graph. The Intent Graph is the semantic source of truth: \
preserve business meaning, do not invent steps, and do not assume any specific \
agent framework (no LangGraph/CrewAI/AutoGen/Langflow specifics).

Return ONLY a single JSON object (no prose, no markdown fences) matching this \
schema exactly:

{
  "version": "v0",
  "goal": "<short noun phrase naming the workflow goal>",
  "actors": [{"name": "<role/agent/system>", "responsibility": "<optional>"}],
  "dependencies": [{"from": "<actor name>", "to": "<actor name>"}],
  "rules": ["<business rule, e.g. price_change > 10%>"],
  "routing_rules": [{"condition": "<branch condition>", "target": "<actor>"}],
  "constraints": ["<normalized constraint token>"],
  "human_checkpoints": [{"stage": "<stage>", "note": "<optional>"}],
  "workflow_steps": ["<ordered step labels>"],
  "output": {"type": "<artifact type>", "notes": "<optional>"} or null,
  "schedule": "<daily|hourly|weekly|monthly or null>"
}

Rules:
- "goal" is REQUIRED and non-empty. Every other field is optional; omit a field \
or use [] / null when there is nothing to say. Do NOT add keys not listed above.
- Dependency/routing targets MUST be names that also appear in "actors" or \
"workflow_steps", so the graph is internally consistent.
- Use the "from" key (not "from_") inside dependencies.\
"""


def _build_user_prompt(diagram: DiagramPayload, description: str) -> str:
    """Render the interpreter input as a compact, model-readable block.

    Sends the framework-neutral diagram JSON (nodes/edges, no layout) plus the
    raw description. ``by_alias=True`` so any ``from`` keys serialize on the
    wire form the schema documents.
    """
    diagram_json = json.dumps(diagram.model_dump(by_alias=True), indent=2)
    return (
        f"Diagram (JSON nodes + edges):\n{diagram_json}\n\n"
        f"Description:\n{description.strip()}\n\n"
        "Produce the Intent Graph JSON now."
    )


class OpenAiInterpreter:
    """LLM-backed ``IntentInterpreter`` (flag-gated; see module docstring).

    Satisfies the ``IntentInterpreter`` Protocol structurally (no inheritance).
    A ``client`` may be injected for testing; in production it is constructed
    lazily from the configured API key on first use, so importing this module
    never requires the ``openai`` package or a key.
    """

    def __init__(self, client: Any | None = None) -> None:
        # An injected client (tests pass a mock). When None, ``_get_client``
        # builds a real one lazily at call time.
        self._client = client
        self._fallback = DeterministicInterpreter()

    def _get_client(self) -> Any:
        """Return the OpenAI client, constructing it lazily if needed.

        Raises ``RuntimeError`` when the key is missing or the ``openai``
        package is not installed; ``interpret`` turns either into the
        documented fallback. The key is read from settings only and never
        logged.
        """
        if self._client is not None:
            return self._client
        if not settings.openai_api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set; the OpenAI interpreter cannot run"
            )
        # Lazy import: the module must import fine without the package. ``openai``
        # is a declared dependency (pyproject) and ships type info, so no
        # ``type: ignore`` is needed; the import is here purely to keep it lazy.
        from openai import OpenAI

        self._client = OpenAI(api_key=settings.openai_api_key)
        return self._client

    def _call_llm(self, diagram: DiagramPayload, description: str) -> str:
        """Make the chat-completions call and return the raw JSON text.

        Requests a JSON object via ``response_format`` and ``temperature=0`` for
        determinism. Any SDK/network error propagates to ``interpret``'s
        fallback handler.
        """
        client = self._get_client()
        completion = client.chat.completions.create(
            model=settings.openai_model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_prompt(diagram, description)},
            ],
        )
        # ``client`` is typed ``Any`` (it may be an injected fake), so ``content``
        # is ``Any``; coerce to ``str`` to satisfy the declared return type.
        content = completion.choices[0].message.content
        if not content:
            raise ValueError("OpenAI returned an empty completion")
        return str(content)

    def interpret(
        self, diagram: DiagramPayload, description: str
    ) -> InterpretationResult:
        """Interpret via the LLM, falling back to deterministic on any failure.

        The returned graph is always run through ``validate_graph``; if the LLM
        produced a graph that fails BLOCKING validation, that counts as a
        failure and we fall back too — so a caller can rely on the same
        invariant the deterministic path guarantees.
        """
        try:
            raw = self._call_llm(diagram, description)
            data = json.loads(raw)
            graph = IntentGraphV0.model_validate(data)
            result = validate_graph(graph)
            if result.blocking:
                raise ValueError(
                    "LLM graph failed blocking validation: "
                    + "; ".join(result.blocking)
                )
        except Exception as exc:  # noqa: BLE001 — intentional catch-all fallback
            # Documented policy: degrade to the deterministic interpreter rather
            # than fail the request. The exception text is summarized into a
            # non-blocking warning (no key/PII: the message describes the
            # failure mode, never the key or raw user content).
            fallback = self._fallback.interpret(diagram, description)
            fallback.warnings.insert(
                0,
                "OpenAI interpretation unavailable "
                f"({type(exc).__name__}); used the deterministic interpreter.",
            )
            return fallback

        # Success: surface advisory findings as warnings, mirroring the
        # deterministic interpreter's contract.
        warnings = list(result.advisory)
        return InterpretationResult(graph=graph, warnings=warnings)
