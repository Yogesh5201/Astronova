"""Error response schema — documents the uniform error body in OpenAPI.

Mirrors the shape produced by ``app.errors.ApiError.to_dict``::

    {"error": {"code": "...", "message": "...", "details": [ ... ]}}
"""

from __future__ import annotations

from typing import Any, List, Optional

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str = Field(..., description="Stable, machine-readable error code.")
    message: str = Field(..., description="Human-readable explanation (safe to show).")
    details: Optional[List[Any]] = Field(
        None,
        description="Optional per-field validation details (for 422 responses).",
    )


class ErrorResponse(BaseModel):
    error: ErrorDetail
