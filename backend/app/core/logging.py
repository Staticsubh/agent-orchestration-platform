"""Logging setup (backend-plan.md §9.3).

Configured once at app startup. Human-readable in ``local``, JSON in ``prod``.
Per the PHI/secret guardrail, logs carry only structural metadata (counts,
provenance, status) — NEVER raw diagram/description/graph content. Content goes
only to the opt-in artifact log (§8), never to logs.

No external log shipping, tracing, or metrics backend in the MVP — those are
execution-runtime-phase observability concerns, deferred (docs/mvp.md Phase 5).
"""

from __future__ import annotations

import json
import logging
from typing import Any


class _JsonFormatter(logging.Formatter):
    """Minimal JSON log formatter for non-local environments."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Promote explicitly-attached structural fields (never content).
        for key in ("event", "interpreter", "graph_version", "n_nodes",
                    "n_actors", "n_warnings", "status", "path", "method"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload)


def configure_logging(environment: str) -> None:
    """Install a single root handler appropriate for the environment.

    Idempotent: re-configuring replaces existing handlers so repeated app
    creation (e.g. in tests) does not stack duplicate output.
    """
    root = logging.getLogger()
    root.handlers.clear()

    handler = logging.StreamHandler()
    if environment == "prod":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(levelname)s %(name)s: %(message)s")
        )
    root.addHandler(handler)
    root.setLevel(logging.INFO)
