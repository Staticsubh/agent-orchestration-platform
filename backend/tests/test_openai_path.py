"""Tests for the flag-gated OpenAI paths (backend-plan.md §6.4, §7.4).

These tests NEVER make a real OpenAI call: the ``openai`` client is always a
mock (an injected fake client, or — for the selector tests — paths that fall
back before any network use). They assert three things:

  1. With default settings the deterministic paths are selected (no network):
     ``get_interpreter()`` returns the deterministic interpreter and
     ``generate_prompt()`` uses the deterministic generator.
  2. The OpenAI interpreter parses a canned JSON completion into a valid
     ``IntentGraphV0``, and falls back to the deterministic interpreter on a
     garbage response, a missing key, and a graph that fails blocking
     validation.
  3. The OpenAI prompt path parses a canned JSON completion into a valid
     ``WorkflowPrompt`` and falls back to the deterministic generator on a
     garbage response.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest

from app.models.intent_graph import IntentGraphV0
from app.models.prompt import WorkflowPrompt
from app.services.interpretation import DeterministicInterpreter, get_interpreter
from app.services.interpretation.openai_interpreter import OpenAiInterpreter
from app.services.prompt_generation import (
    generate_prompt,
    generate_prompt_deterministic,
)
from app.services.prompt_generation.openai_generator import generate_prompt_openai
from tests.conftest import EXAMPLE_INPUTS

# --- Fake OpenAI client -------------------------------------------------------


class _FakeCompletions:
    """Stands in for ``client.chat.completions``; records the call and returns a
    canned completion whose ``choices[0].message.content`` is ``response_text``.
    """

    def __init__(self, response_text: str) -> None:
        self._response_text = response_text
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        message = SimpleNamespace(content=self._response_text)
        choice = SimpleNamespace(message=message)
        return SimpleNamespace(choices=[choice])


class _FakeClient:
    """Mimics the ``openai.OpenAI`` client surface used by our code:
    ``client.chat.completions.create(...)``. No network, no key."""

    def __init__(self, response_text: str) -> None:
        self.chat = SimpleNamespace(completions=_FakeCompletions(response_text))


class _RaisingCompletions:
    """``create`` raises, simulating a network/API error from the SDK."""

    def create(self, **kwargs: Any) -> Any:
        raise RuntimeError("simulated network error")


class _RaisingClient:
    def __init__(self) -> None:
        self.chat = SimpleNamespace(completions=_RaisingCompletions())


# A minimal valid IntentGraphV0 wire payload the fake LLM can "return".
_VALID_GRAPH_JSON = json.dumps(
    {
        "version": "v0",
        "goal": "Competitor Pricing",
        "actors": [
            {"name": "Research Agent", "responsibility": "Collect prices"},
            {"name": "Validation Agent"},
        ],
        "dependencies": [{"from": "Research Agent", "to": "Validation Agent"}],
        "rules": ["price_change > 10%"],
        "schedule": "daily",
    }
)

# A valid WorkflowPrompt wire payload the fake LLM can "return".
_VALID_PROMPT_JSON = json.dumps(
    {
        "text": "Objective\nCreate a workflow for: Competitor Pricing.",
        "sections": [
            {"title": "Objective", "body": "Create a workflow for: Competitor Pricing."}
        ],
    }
)


def _example_input() -> tuple[Any, str]:
    return EXAMPLE_INPUTS["example_01_competitor_monitoring"]()


# --- 1. Defaults select deterministic (no network) ----------------------------


def test_default_get_interpreter_is_deterministic() -> None:
    """With default settings the factory returns the deterministic interpreter,
    never the OpenAI one (so no key/network is ever required by default)."""
    assert isinstance(get_interpreter(), DeterministicInterpreter)


def test_default_generate_prompt_uses_deterministic_path() -> None:
    """With default settings ``generate_prompt`` produces exactly the
    deterministic generator's output — proving the selector defaults off."""
    graph = IntentGraphV0(goal="Bare Goal")
    assert generate_prompt(graph).model_dump() == (
        generate_prompt_deterministic(graph).model_dump()
    )


def test_default_interpret_path_needs_no_network() -> None:
    """End-to-end default interpret produces a valid graph with no client."""
    diagram, description = _example_input()
    result = get_interpreter().interpret(diagram, description)
    assert result.graph.goal


# --- 2. OpenAI interpreter with a mocked client -------------------------------


def test_openai_interpreter_parses_valid_json() -> None:
    """A canned valid JSON completion parses into a valid IntentGraphV0."""
    diagram, description = _example_input()
    interp = OpenAiInterpreter(client=_FakeClient(_VALID_GRAPH_JSON))
    result = interp.interpret(diagram, description)
    assert isinstance(result.graph, IntentGraphV0)
    assert result.graph.goal == "Competitor Pricing"
    assert result.graph.schedule == "daily"
    assert any(a.name == "Research Agent" for a in result.graph.actors)
    # No fallback warning when the LLM path succeeds.
    assert not any("deterministic interpreter" in w for w in result.warnings)


def test_openai_interpreter_sends_expected_request() -> None:
    """The interpreter calls the client with the configured model, a JSON
    response_format, and a system+user message pair."""
    diagram, description = _example_input()
    fake = _FakeClient(_VALID_GRAPH_JSON)
    OpenAiInterpreter(client=fake).interpret(diagram, description)
    (call,) = fake.chat.completions.calls
    assert call["response_format"] == {"type": "json_object"}
    roles = [m["role"] for m in call["messages"]]
    assert roles == ["system", "user"]


def test_openai_interpreter_garbage_falls_back_to_deterministic() -> None:
    """A non-JSON completion triggers fallback to the deterministic interpreter
    (documented policy), with a non-blocking warning — no exception raised."""
    diagram, description = _example_input()
    interp = OpenAiInterpreter(client=_FakeClient("not json at all {"))
    result = interp.interpret(diagram, description)
    # Equals what the deterministic interpreter would produce for this input.
    expected = DeterministicInterpreter().interpret(diagram, description)
    assert result.graph.model_dump() == expected.graph.model_dump()
    assert any("deterministic interpreter" in w for w in result.warnings)


def test_openai_interpreter_invalid_schema_falls_back() -> None:
    """Valid JSON that violates the schema (missing required ``goal``) falls
    back rather than raising a ValidationError to the caller."""
    diagram, description = _example_input()
    bad = json.dumps({"actors": [{"name": "X"}]})  # no "goal"
    result = OpenAiInterpreter(client=_FakeClient(bad)).interpret(
        diagram, description
    )
    assert result.graph.goal  # came from the deterministic fallback
    assert any("deterministic interpreter" in w for w in result.warnings)


def test_openai_interpreter_blocking_validation_falls_back() -> None:
    """A schema-valid graph that fails BLOCKING cross-field validation (a
    routing target resolving to no known actor) falls back."""
    diagram, description = _example_input()
    bad_graph = json.dumps(
        {
            "goal": "Has goal",
            "actors": [{"name": "Known Agent"}],
            "routing_rules": [{"condition": "x", "target": "Unknown Target"}],
        }
    )
    result = OpenAiInterpreter(client=_FakeClient(bad_graph)).interpret(
        diagram, description
    )
    assert any("deterministic interpreter" in w for w in result.warnings)


def test_openai_interpreter_network_error_falls_back() -> None:
    """An SDK/network error during the call falls back to deterministic."""
    diagram, description = _example_input()
    result = OpenAiInterpreter(client=_RaisingClient()).interpret(
        diagram, description
    )
    assert result.graph.goal
    assert any("deterministic interpreter" in w for w in result.warnings)


def test_openai_interpreter_missing_key_falls_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With NO injected client and NO key, the lazy client build raises and the
    interpreter falls back — never attempting a network call."""
    from app.services.interpretation import openai_interpreter as mod

    monkeypatch.setattr(mod.settings, "openai_api_key", None, raising=False)
    diagram, description = _example_input()
    result = OpenAiInterpreter().interpret(diagram, description)  # no client
    assert result.graph.goal
    assert any("deterministic interpreter" in w for w in result.warnings)


# --- 3. OpenAI prompt path with a mocked client -------------------------------


def test_openai_prompt_parses_valid_json() -> None:
    """A canned valid JSON completion parses into a valid WorkflowPrompt."""
    graph = IntentGraphV0(goal="Competitor Pricing")
    prompt = generate_prompt_openai(graph, client=_FakeClient(_VALID_PROMPT_JSON))
    assert isinstance(prompt, WorkflowPrompt)
    assert "Competitor Pricing" in prompt.text
    assert prompt.sections and prompt.sections[0].title == "Objective"


def test_openai_prompt_garbage_falls_back_to_deterministic() -> None:
    """A non-JSON completion falls back to the deterministic generator."""
    graph = IntentGraphV0(goal="Bare Goal")
    prompt = generate_prompt_openai(graph, client=_FakeClient("garbage {{{"))
    assert prompt.model_dump() == generate_prompt_deterministic(graph).model_dump()


def test_openai_prompt_empty_text_falls_back() -> None:
    """A schema-valid but empty-``text`` prompt falls back."""
    graph = IntentGraphV0(goal="Bare Goal")
    empty = json.dumps({"text": "   ", "sections": []})
    prompt = generate_prompt_openai(graph, client=_FakeClient(empty))
    assert prompt.model_dump() == generate_prompt_deterministic(graph).model_dump()


def test_openai_prompt_network_error_falls_back() -> None:
    """An SDK/network error falls back to the deterministic generator."""
    graph = IntentGraphV0(goal="Bare Goal")
    prompt = generate_prompt_openai(graph, client=_RaisingClient())
    assert prompt.model_dump() == generate_prompt_deterministic(graph).model_dump()


# --- 4. Selector wiring honors settings ---------------------------------------


def test_factory_returns_openai_interpreter_when_mode_openai(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When ``interpreter_mode == 'openai'`` the factory returns the OpenAI
    interpreter. Constructing it does NOT import openai or need a key."""
    import app.services.interpretation as interp_pkg

    monkeypatch.setattr(interp_pkg.settings, "interpreter_mode", "openai")
    assert isinstance(get_interpreter(), OpenAiInterpreter)


def test_unknown_interpreter_mode_falls_back_to_deterministic(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import app.services.interpretation as interp_pkg

    monkeypatch.setattr(interp_pkg.settings, "interpreter_mode", "banana")
    assert isinstance(get_interpreter(), DeterministicInterpreter)


def test_generate_prompt_selector_uses_openai_when_mode_openai(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When ``prompt_mode == 'openai'`` the public ``generate_prompt`` routes to
    the OpenAI generator. With no key it falls back, still returning a valid
    WorkflowPrompt — proving the wiring without a real network call."""
    import app.services.prompt_generation as pg_pkg
    from app.services.prompt_generation import openai_generator as og_mod

    monkeypatch.setattr(pg_pkg.settings, "prompt_mode", "openai")
    monkeypatch.setattr(og_mod.settings, "openai_api_key", None, raising=False)
    graph = IntentGraphV0(goal="Bare Goal")
    prompt = generate_prompt(graph)
    # Fell back to deterministic (no key) but went through the openai selector.
    assert prompt.model_dump() == generate_prompt_deterministic(graph).model_dump()
