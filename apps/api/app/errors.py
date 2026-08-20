"""HTTP error taxonomy for the API — a pure mapping, no FastAPI import.

This module translates the engine's exception taxonomy
(``astrova_ephemeris.errors``) into a small, stable HTTP error shape. It is
deliberately free of FastAPI/Starlette/pydantic so the mapping itself can be
unit-tested with no web framework installed.

Two integrity rules shape the mapping:

* **Never leak internals.** For 5xx errors we return a fixed, safe message and a
  stable ``code``; the underlying exception text (which may contain file paths
  or environment details) is never placed in the response body. The caller is
  expected to log the real exception server-side.
* **Be honest to the client.** Bad *input* is a 4xx the caller can fix; a
  missing/misconfigured engine is a 503 (the service, not the request, is at
  fault); a genuine calculation failure or broken internal invariant is a 500.

The response body shape is uniform for every error::

    {"error": {"code": "<stable_code>", "message": "<human message>",
               "details": [ ... ]}}   # "details" only when present
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional

from .engine_bridge import (
    AstrovaEphemerisError,
    BirthDataError,
    ChartValidationError,
    ConfigurationError,
    EphemerisCalculationError,
    EphemerisDataMissingError,
    ReportContractError,
    SilentFallbackDetectedError,
    SwissEphemerisUnavailableError,
    TimezoneResolutionError,
)


@dataclass(frozen=True)
class ApiError:
    """A framework-agnostic description of an HTTP error response."""

    status_code: int
    code: str
    message: str
    details: Optional[List[Any]] = None

    def to_dict(self) -> dict:
        body: dict = {"error": {"code": self.code, "message": self.message}}
        if self.details is not None:
            body["error"]["details"] = self.details
        return body


# --- Fixed, safe messages for server-side (5xx) failures. --------------------
# These intentionally do NOT echo the exception text.
_MSG_ENGINE_UNAVAILABLE = (
    "The astrology calculation engine is unavailable on the server "
    "(Swiss Ephemeris is not installed). No result can be produced."
)
_MSG_DATA_MISSING = (
    "The astrology engine is not fully provisioned on the server "
    "(ephemeris data files are missing). No result can be produced."
)
_MSG_PRECISION_UNAVAILABLE = (
    "The astrology engine could not calculate at the required precision on the "
    "server. Rather than return a degraded result, the request was refused."
)
_MSG_CALCULATION_FAILED = "The astrology engine failed to complete the calculation."
_MSG_INTERNAL = "An unexpected internal error occurred while generating the chart."


# A catch-all for any exception that is not part of the engine taxonomy.
INTERNAL_ERROR = ApiError(
    status_code=500, code="internal_error", message=_MSG_INTERNAL
)


def classify_engine_error(exc: AstrovaEphemerisError) -> ApiError:
    """Map an engine exception to an :class:`ApiError`.

    Order matters: the most specific subclasses are checked first
    (``TimezoneResolutionError`` is a ``BirthDataError``;
    ``SwissEphemerisUnavailableError`` etc. are ``AstrovaEphemerisError``).
    """
    # --- 4xx: the request is at fault and the caller can fix it. -------------
    if isinstance(exc, TimezoneResolutionError):
        # str(exc) here is engine-authored, user-facing validation text (e.g.
        # "unknown timezone 'Mars/Phobos'") — safe and helpful to surface.
        return ApiError(422, "timezone_resolution_failed", str(exc))
    if isinstance(exc, BirthDataError):
        return ApiError(422, "invalid_birth_data", str(exc))

    # --- 503: the service is not ready; the request itself may be fine. ------
    if isinstance(exc, SwissEphemerisUnavailableError):
        return ApiError(503, "engine_unavailable", _MSG_ENGINE_UNAVAILABLE)
    if isinstance(exc, EphemerisDataMissingError):
        return ApiError(503, "ephemeris_data_missing", _MSG_DATA_MISSING)
    if isinstance(exc, SilentFallbackDetectedError):
        return ApiError(503, "ephemeris_precision_unavailable", _MSG_PRECISION_UNAVAILABLE)

    # --- 500: a genuine failure or broken internal invariant. ----------------
    if isinstance(exc, EphemerisCalculationError):
        return ApiError(500, "calculation_failed", _MSG_CALCULATION_FAILED)
    if isinstance(exc, ChartValidationError):
        return ApiError(500, "chart_validation_failed", _MSG_INTERNAL)
    if isinstance(exc, ReportContractError):
        return ApiError(500, "report_contract_failed", _MSG_INTERNAL)
    if isinstance(exc, ConfigurationError):
        return ApiError(500, "configuration_error", _MSG_INTERNAL)

    # Base class / any unlisted engine error.
    return ApiError(500, "engine_error", _MSG_INTERNAL)
