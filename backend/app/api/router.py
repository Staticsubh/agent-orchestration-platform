"""API router aggregator (backend-plan.md §5, §4.4).

Includes one router per resource. This is the single seam where a future
``/v1`` URL prefix would attach (§4.4) — a one-line change here, not a sprawling
refactor — so URL versioning is reserved without being built.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import diagrams, intent_graphs, system

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(diagrams.router)
api_router.include_router(intent_graphs.router)

# TODO(§4.4): when API URL versioning is scheduled, mount the resource routers
# under a versioned APIRouter(prefix="/v1") here. The schema is already
# versioned via IntentGraphV0.version, which is where breaking change originates.
