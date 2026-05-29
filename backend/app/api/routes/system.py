"""System routes — health probe (backend-plan.md §4.1, §9.4).

``GET /health`` stays dependency-free in the MVP (returns ``{status: "ok"}``).
A deep ``GET /health/ready`` that checks Postgres is reserved for when
persistence is on the request path — which it is not (§8). Documented, not built.
"""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["system"])


@router.get("/health")
def health_check() -> dict[str, str]:
    # TODO(§9.4): add a /health/ready dependency probe only when persistence is
    # on the request path.
    return {"status": "ok"}
