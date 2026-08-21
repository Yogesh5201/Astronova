"""Application assembly: the FastAPI app, CORS, exception handlers, and routers.

This module wires the pieces together and owns the translation of *all* errors
into the API's single, uniform error envelope. It is the only place that maps the
engine's exception taxonomy onto HTTP status codes, and it guarantees that
Python stack traces and internal details never reach the client (5xx bodies are
fixed, safe messages; the real exception is logged server-side).

Run locally with::

    uvicorn app.main:app --reload

(from the ``apps/api`` directory, after ``pip install -r requirements.txt``).
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import Settings
from .engine_bridge import AstrovaEphemerisError
from .errors import INTERNAL_ERROR, ApiError, classify_engine_error
from .routes import charts as charts_routes
from .routes import health as health_routes
from .routes import ai as ai_routes

logger = logging.getLogger("astrova.api")

# Stable codes for the framework-level HTTP errors we reshape into our envelope.
_HTTP_ERROR_CODES = {
    404: "not_found",
    405: "method_not_allowed",
    406: "not_acceptable",
    415: "unsupported_media_type",
}


def _json_error(err: ApiError) -> JSONResponse:
    return JSONResponse(status_code=err.status_code, content=err.to_dict())


def _sanitize_validation_errors(errors) -> list:
    """Reduce pydantic's error list to a JSON-safe, non-leaky shape.

    pydantic's raw errors can carry an ``input`` echo and a ``ctx`` holding live
    exception objects; we keep only location, message, and type.
    """
    cleaned = []
    for e in errors:
        cleaned.append(
            {
                "loc": [str(part) for part in e.get("loc", [])],
                "msg": str(e.get("msg", "")),
                "type": str(e.get("type", "")),
            }
        )
    return cleaned


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AstrovaEphemerisError)
    async def _handle_engine_error(request: Request, exc: AstrovaEphemerisError):
        api_error = classify_engine_error(exc)
        if api_error.status_code >= 500:
            # Full detail (incl. traceback) to the server log ONLY.
            logger.exception("Engine error on %s %s", request.method, request.url.path)
        else:
            logger.info(
                "Rejected %s %s: %s (%s)",
                request.method,
                request.url.path,
                api_error.code,
                exc.__class__.__name__,
            )
        return _json_error(api_error)

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(request: Request, exc: RequestValidationError):
        api_error = ApiError(
            status_code=422,
            code="validation_error",
            message="Request validation failed.",
            details=_sanitize_validation_errors(exc.errors()),
        )
        return _json_error(api_error)

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http_exception(request: Request, exc: StarletteHTTPException):
        code = _HTTP_ERROR_CODES.get(exc.status_code, "http_error")
        message = exc.detail if isinstance(exc.detail, str) else "HTTP error."
        return _json_error(ApiError(exc.status_code, code, message))

    @app.exception_handler(Exception)
    async def _handle_unexpected(request: Request, exc: Exception):
        # Anything not otherwise handled: never leak it. Log fully, return generic.
        logger.exception(
            "Unhandled error on %s %s", request.method, request.url.path
        )
        return _json_error(INTERNAL_ERROR)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and return the FastAPI application."""
    settings = settings or Settings.from_env()

    app = FastAPI(
        title=settings.title,
        version=settings.version,
        description=settings.description,
        openapi_tags=[
            {"name": "health", "description": "Process liveness. Does not touch the engine."},
            {"name": "charts", "description": "Deterministic chart + composite report calculation."},
            {"name": "ai", "description": "AI Astrologer interpretations."}
        ],
    )

    # Development-friendly CORS. Tighten in production by setting
    # ASTROVA_API_CORS_ORIGINS to an explicit allowlist (see app/config.py).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    _register_exception_handlers(app)

    # Health lives at the root; the chart API is versioned under /api/v1.
    app.include_router(health_routes.router)
    app.include_router(charts_routes.router, prefix=settings.api_v1_prefix)
    app.include_router(ai_routes.router, prefix=settings.api_v1_prefix)

    return app


# Module-level ASGI app for `uvicorn app.main:app`.
app = create_app()
