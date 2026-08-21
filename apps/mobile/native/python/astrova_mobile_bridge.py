"""On-device bridge: birth JSON -> Astrova report JSON (runs inside the phone).

This is the on-device analogue of the server-side FastAPI adapter
(apps/api/app/services/astrology.py). It is executed INSIDE the Android app by
Chaquopy (embedded CPython), and it does exactly what the server adapter does
and nothing more:

    1. Build the engine's own ``BirthData`` from a validated payload (adding the
       one calendar-validity check pydantic ranges cannot express).
    2. Call the deterministic engine's ``calculate_chart`` then ``full_report``.
    3. Return the engine's FROZEN report envelope verbatim, as JSON.

It performs NO astrology and defines NO response format of its own: the report
is exactly what ``astrova_ephemeris.service`` emits, governed by the engine's
frozen report contract. Swiss Ephemeris remains the single source of truth; this
file only marshals data across the JS <-> Python boundary and maps engine
failures onto the app's existing ApiError codes.

It is kept OUTSIDE the ``astrova_ephemeris`` package on purpose, so the
deterministic engine and its report contract remain untouched (mirroring the
"purely additive" rule the API layer follows).

Boundary contract with the native (Kotlin) module
--------------------------------------------------
``calculate_report_json(birth_json, ephe_path, options_json="")`` returns a JSON
STRING that is ALWAYS one of:

    {"ok": true,  "report": { ...frozen report envelope... }}
    {"ok": false, "error": {"code": "<ApiErrorCode>", "message": "<text>"}}

Returning a wrapper (instead of raising across the language boundary) keeps the
Kotlin side trivial and lets the JS OfflineEngineClient map failures to the same
ApiError type the HTTP client already produces.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any, Dict, Optional

# The engine package is placed on Chaquopy's Python source path by the Expo
# config plugin (withAstrovaChaquopy). Importing `service` does NOT import Swiss
# Ephemeris; the native binding is imported lazily only when a chart is computed.
from astrova_ephemeris import service
from astrova_ephemeris.contract import BirthData
from astrova_ephemeris.errors import (
    AstrovaEphemerisError,
    BirthDataError,
    TimezoneResolutionError,
    ConfigurationError,
    SwissEphemerisUnavailableError,
    EphemerisDataMissingError,
    SilentFallbackDetectedError,
    EphemerisCalculationError,
    ChartValidationError,
    ReportContractError,
)


def _classify(exc: Exception) -> str:
    """Map an engine exception onto the app's ApiError ``code`` string.

    Mirrors the server-side classifier (apps/api/app/errors.py) so the offline
    path surfaces the SAME codes the UI already knows how to render. Order
    matters: check subclasses before their bases (TimezoneResolutionError is a
    BirthDataError; every engine error is an AstrovaEphemerisError).
    """
    if isinstance(exc, TimezoneResolutionError):
        return "timezone_resolution_failed"
    if isinstance(exc, BirthDataError):
        return "invalid_birth_data"
    if isinstance(exc, ConfigurationError):
        return "configuration_error"
    if isinstance(exc, SwissEphemerisUnavailableError):
        return "engine_unavailable"
    if isinstance(exc, EphemerisDataMissingError):
        return "ephemeris_data_missing"
    if isinstance(exc, SilentFallbackDetectedError):
        return "ephemeris_precision_unavailable"
    if isinstance(exc, EphemerisCalculationError):
        return "calculation_failed"
    if isinstance(exc, ChartValidationError):
        return "chart_validation_failed"
    if isinstance(exc, ReportContractError):
        return "report_contract_failed"
    if isinstance(exc, AstrovaEphemerisError):
        return "engine_error"
    return "internal_error"


def _build_birth_data(payload: Dict[str, Any]) -> BirthData:
    """Construct the engine's BirthData from an already-validated payload.

    Same contract as the server adapter's ``build_birth_data``: the app's form
    (utils/validation) and the request types already enforce presence, types,
    and ranges; here we add only the check those cannot express -- that the
    fields form a REAL calendar moment -- raising the engine's own
    BirthDataError (so it classifies as ``invalid_birth_data``) if not.
    """
    try:
        datetime(
            int(payload["year"]),
            int(payload["month"]),
            int(payload["day"]),
            int(payload["hour"]),
            int(payload["minute"]),
            int(payload.get("second", 0)),
        )
    except (ValueError, KeyError, TypeError) as exc:
        raise BirthDataError(f"invalid date/time: {exc}") from exc

    return BirthData(
        year=payload["year"],
        month=payload["month"],
        day=payload["day"],
        hour=payload["hour"],
        minute=payload["minute"],
        second=payload.get("second", 0),
        latitude=payload["latitude"],
        longitude=payload["longitude"],
        iana_timezone=payload["iana_timezone"],
        time_accuracy=payload.get("time_accuracy", "exact"),
        place_label=payload.get("place_label"),
        fold=payload.get("fold", 0),
    )


def _report_kwargs(options: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Translate the app's optional ChartOptions into full_report kwargs.

    Only forwards keys the caller actually supplied, so anything omitted falls
    through to the engine's authoritative defaults (all sections; full
    Shodasavarga; conservative node aspects). ``dasha_levels`` is handled
    separately because it belongs to calculate_chart, not full_report.
    """
    kwargs: Dict[str, Any] = {}
    if not options:
        return kwargs
    if options.get("sections") is not None:
        kwargs["include"] = options["sections"]
    if options.get("vargas") is not None:
        kwargs["vargas"] = options["vargas"]
    if options.get("node_aspects") is not None:
        kwargs["node_aspects"] = options["node_aspects"]
    if options.get("mangal_include_second") is not None:
        kwargs["mangal_include_second"] = bool(options["mangal_include_second"])
    if options.get("include_nodes_in_moon_yogas") is not None:
        kwargs["include_nodes_in_moon_yogas"] = bool(
            options["include_nodes_in_moon_yogas"]
        )
    return kwargs


def calculate_report_json(
    birth_json: str,
    ephe_path: str,
    options_json: str = "",
) -> str:
    """Compute one natal report on-device and return it as a JSON string.

    Parameters
    ----------
    birth_json:
        JSON object matching the app's ``BirthDataInput`` / request ``birth``.
    ephe_path:
        Absolute on-device directory holding the Swiss Ephemeris ``.se1`` files
        (extracted from app assets by the native module). Passed explicitly AND
        exported to the environment so ``CalculationConfig.from_env`` and the
        engine agree on real ``swieph`` mode -- never the Moshier fallback.
    options_json:
        Optional JSON object mirroring ``ChartOptionsInput``. Empty => engine
        defaults (which compute every section; gochara degrades to unavailable
        on a natal-only report, exactly as on the server).

    Returns
    -------
    A JSON string: ``{"ok": true, "report": {...}}`` on success, or
    ``{"ok": false, "error": {"code", "message"}}`` on any failure. It never
    raises across the boundary and never fabricates a result.
    """
    try:
        # Pin real Swiss Ephemeris + point it at the bundled data. Setting these
        # before the engine reads its config guarantees swieph mode; if the data
        # were missing the engine HARD-FAILS (EphemerisDataMissingError) rather
        # than silently dropping to lower-precision Moshier.
        os.environ["ASTROVA_EPHEMERIS_MODE"] = "swieph"
        os.environ["ASTROVA_EPHE_PATH"] = ephe_path

        birth_payload = json.loads(birth_json)
        options = json.loads(options_json) if options_json else None

        dasha_levels = 2
        if options and options.get("dasha_levels") is not None:
            dasha_levels = int(options["dasha_levels"])

        birth = _build_birth_data(birth_payload)

        chart = service.calculate_chart(
            birth,
            ephe_path=ephe_path,
            dasha_levels=dasha_levels,
        )
        report = service.full_report(chart, **_report_kwargs(options))

        return json.dumps({"ok": True, "report": report}, ensure_ascii=False)
    except Exception as exc:  # noqa: BLE001 - deliberately total: never crash the app
        return json.dumps(
            {"ok": False, "error": {"code": _classify(exc), "message": str(exc)}},
            ensure_ascii=False,
        )


def probe(ephe_path: str = "") -> str:
    """Cheap engine self-check for the native ``probe()`` call (no chart math).

    Confirms the three things that must all hold for an offline calculation to
    succeed, in increasing order of on-device risk:

        (a) the deterministic engine package imports (already true if this
            module imported at all);
        (b) the Swiss Ephemeris C binding imports -- ``import swisseph``, exactly
            as ``engine.py`` does. THIS is the real Android risk: it only
            succeeds if pyswisseph's native extension built and loaded under
            Chaquopy;
        (c) the ephemeris data directory exists and holds the required ``.se1``
            files (the engine hard-fails without them rather than dropping to a
            lower-precision fallback).

    Returns the SAME JSON wrapper shape as :func:`calculate_report_json`:
    ``{"ok": true, "report": null}`` when the engine can calculate, or
    ``{"ok": false, "error": {"code", "message"}}`` otherwise. Never raises.
    """
    try:
        ephe = ephe_path or os.environ.get("ASTROVA_EPHE_PATH", "")
        # (b) The one import that can genuinely fail on Android.
        try:
            import swisseph  # noqa: F401
        except Exception as exc:  # noqa: BLE001
            raise SwissEphemerisUnavailableError(
                f"Swiss Ephemeris binding failed to import on-device: {exc}"
            ) from exc
        # (c) Real data files must be present at a real filesystem path.
        required = ("sepl_18.se1", "semo_18.se1")
        if not ephe or not os.path.isdir(ephe):
            raise EphemerisDataMissingError(
                f"ephemeris data directory not found: {ephe!r}"
            )
        missing = [f for f in required if not os.path.isfile(os.path.join(ephe, f))]
        if missing:
            raise EphemerisDataMissingError(
                f"missing ephemeris files in {ephe!r}: {', '.join(missing)}"
            )
        return json.dumps({"ok": True, "report": None}, ensure_ascii=False)
    except Exception as exc:  # noqa: BLE001 - total, like the main entry point
        return json.dumps(
            {"ok": False, "error": {"code": _classify(exc), "message": str(exc)}},
            ensure_ascii=False,
        )


def selftest() -> str:
    """Tiny smoke test callable from the native side during the feasibility spike.

    Confirms the engine imports AND that real Swiss Ephemeris is reachable, by
    computing one known chart. Returns the same JSON wrapper as the real call.
    """
    sample = json.dumps(
        {
            "year": 1990, "month": 1, "day": 1,
            "hour": 12, "minute": 0, "second": 0,
            "latitude": 28.6139, "longitude": 77.2090,
            "iana_timezone": "Asia/Kolkata", "time_accuracy": "exact",
            "place_label": "New Delhi, India",
        }
    )
    # ephe_path is injected by the caller during the spike.
    return calculate_report_json(sample, os.environ.get("ASTROVA_EPHE_PATH", ""))
