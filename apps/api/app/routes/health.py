"""Liveness endpoint.

``GET /health`` returns ``{"status": "ok"}`` and, by design, does **not** import
or invoke the astrology engine — it is a pure process-liveness check that stays
green even if Swiss Ephemeris is unavailable. This module imports only FastAPI.
"""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    summary="Liveness check",
    response_model=dict,
    responses={200: {"content": {"application/json": {"example": {"status": "ok"}}}}},
)
def health() -> dict:
    """Return a static liveness marker. Does not touch the engine."""
    return {"status": "ok"}
