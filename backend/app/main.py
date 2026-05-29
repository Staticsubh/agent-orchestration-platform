"""FastAPI application factory + cross-cutting wiring (backend-plan.md §9).

``create_app()`` assembles the MVP backend: the resource routers, CORS for the
browser frontend, structured logging, and the three exception handlers that
guarantee EVERY non-2xx response is the single ``ApiErrorResponse`` envelope the
frontend codes against (frontend-plan §6.4).
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import settings
from app.core.errors import AppError, ErrorCode
from app.core.logging import configure_logging
from app.models.api import ApiErrorBody, ApiErrorResponse
from app.models.intent_graph import JsonValue

logger = logging.getLogger("app.main")


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: JsonValue | None = None,
) -> JSONResponse:
    """Serialize an error into the one ``ApiErrorResponse`` envelope."""
    body = ApiErrorResponse(
        error=ApiErrorBody(code=code, message=message, details=details)
    )
    return JSONResponse(status_code=status_code, content=body.model_dump())


def _register_exception_handlers(app: FastAPI) -> None:
    """Three handlers so every failure looks identical to the client (§9.2)."""

    @app.exception_handler(AppError)
    async def _handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        # Expected, client-facing failures raised by services.
        return _error_response(
            exc.http_status, exc.code, exc.message, exc.details
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Repackage FastAPI/Pydantic request validation into the same envelope,
        # carrying the field-error list so the UI can show field-level feedback.
        # str()-normalize errors so the payload is JSON-serializable.
        details: JsonValue = [
            {
                "loc": [str(part) for part in err.get("loc", [])],
                "msg": str(err.get("msg", "")),
                "type": str(err.get("type", "")),
            }
            for err in exc.errors()
        ]
        return _error_response(
            422,
            ErrorCode.VALIDATION_ERROR,
            "Request validation failed.",
            details,
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        # Catch-all: log with stack, return a generic error with NO internals in
        # the body (org guardrail: no leaking).
        logger.exception("unhandled error", extra={"event": "internal_error"})
        return _error_response(
            500,
            ErrorCode.INTERNAL_ERROR,
            "An internal error occurred.",
        )


def create_app() -> FastAPI:
    configure_logging(settings.environment)

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "Intent-to-Agent-Orchestration MVP API: "
            "diagram + description -> Intent Graph -> workflow prompt."
        ),
    )

    # CORS so the browser frontend (Next.js, localhost:3000 by default) can call
    # the API directly — the frontend makes all calls client-side, no BFF
    # (frontend-plan §7.4), which requires CORS here (§9.4).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    _register_exception_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
