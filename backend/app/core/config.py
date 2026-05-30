"""Application configuration (backend-plan.md §9.1).

All settings are env-overridable via ``pydantic-settings`` (``.env`` supported).
The defaults make the deterministic, no-database, CORS-to-localhost
configuration the zero-config local default — ``docker compose up`` works with
no ``.env`` edits.
"""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Intent-to-Agent-Orchestration API"
    # local | dev | prod — drives docs exposure and log format.
    environment: str = "local"

    database_url: str = (
        "postgresql://orchestration:orchestration@localhost:5432/agent_orchestration"
    )

    # deterministic | openai — selects the interpreter implementation (§6.1).
    # The OpenAI path (§6.4) is OFF by default and gated behind the project's PHI
    # prerequisite: enabling it sends user workflow content to an external LLM,
    # which must be reviewed first (CLAUDE.md / docs/backend-plan.md §6.4 / the
    # athenahealth PHI guidance). The deterministic interpreter remains the
    # zero-config default — the app runs with no key and no network.
    interpreter_mode: str = "deterministic"

    # deterministic | openai — selects the prompt generator (§7). Same PHI gate
    # as ``interpreter_mode``: the OpenAI path sends the Intent Graph to an
    # external LLM. Deterministic (rule-based, traceable) is the default.
    prompt_mode: str = "deterministic"

    # The OpenAI API key. Sourced ONLY from the environment variable
    # ``OPENAI_API_KEY`` (pydantic-settings lowercases attribute names, so an
    # explicit ``validation_alias`` pins the env-var name regardless of case).
    # Default ``None`` keeps the OpenAI paths inert: with no key set, the
    # interpreter/generator never attempt a network call. NEVER hardcode a key.
    openai_api_key: str | None = Field(
        default=None, validation_alias="OPENAI_API_KEY"
    )

    # The OpenAI model used by both OpenAI paths when enabled. Env-overridable
    # via ``OPENAI_MODEL``. A small, inexpensive default.
    openai_model: str = "gpt-4o-mini"

    # Gates the optional artifact log (§8). Off by default: the MVP runs
    # correctly with no database, and nothing on the request path depends on it.
    persistence_enabled: bool = False

    # The Next.js dev origin; the browser frontend calls the API directly, so
    # CORS must allow it (frontend-plan §7.4).
    cors_allow_origins: list[str] = ["http://localhost:3000"]

    # FUTURE (not read in the MVP; documented so the shape is anticipated):
    #   anthropic_api_key: str | None = None   # an alternate LLM provider
    #   log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        # Accept both the field name and its validation_alias (case-insensitive)
        # when reading env vars, so OPENAI_API_KEY maps onto ``openai_api_key``.
        populate_by_name=True,
        case_sensitive=False,
    )


settings = Settings()
