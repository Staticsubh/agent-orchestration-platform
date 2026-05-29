"""Application configuration (backend-plan.md §9.1).

All settings are env-overridable via ``pydantic-settings`` (``.env`` supported).
The defaults make the deterministic, no-database, CORS-to-localhost
configuration the zero-config local default — ``docker compose up`` works with
no ``.env`` edits.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Intent-to-Agent-Orchestration API"
    # local | dev | prod — drives docs exposure and log format.
    environment: str = "local"

    database_url: str = (
        "postgresql://orchestration:orchestration@localhost:5432/agent_orchestration"
    )

    # deterministic | llm — selects the interpreter implementation (§6.1).
    # "llm" is reserved and gated behind a PHI prerequisite (§6.4); not built yet.
    interpreter_mode: str = "deterministic"

    # Gates the optional artifact log (§8). Off by default: the MVP runs
    # correctly with no database, and nothing on the request path depends on it.
    persistence_enabled: bool = False

    # The Next.js dev origin; the browser frontend calls the API directly, so
    # CORS must allow it (frontend-plan §7.4).
    cors_allow_origins: list[str] = ["http://localhost:3000"]

    # FUTURE (not read in the MVP; documented so the shape is anticipated):
    #   anthropic_api_key: str | None = None   # only when interpreter_mode="llm"
    #   log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
