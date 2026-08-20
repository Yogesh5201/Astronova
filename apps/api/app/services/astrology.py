"""The adapter between validated HTTP input and the deterministic engine.

This is the heart of the "thin layer" promise. It does three things and nothing
more:

1. ``build_birth_data`` — turn an already-validated request payload into the
   engine's own :class:`BirthData` contract object (adding a calendar-validity
   check so an impossible date like Feb 30 becomes a clean 4xx instead of a
   surprise 5xx deep in the engine).
2. ``default_calculator`` / ``get_calculator`` — the seam that invokes the
   engine's ``calculate_chart``. It is injected as a FastAPI dependency so tests
   can substitute an offline chart builder and exercise the full request path
   without Swiss Ephemeris.
3. ``compute_report`` — hand the engine-produced chart to the engine's own
   ``full_report`` and return its envelope **unchanged**.

It performs **no astrology calculation** and defines **no response format** of
its own: the returned report is exactly what ``astrova_ephemeris.service`` emits,
governed by the engine's frozen ``report_contract``. This module imports neither
FastAPI nor pydantic, so it is unit-testable with no web dependency present.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from ..engine_bridge import (
    BirthData,
    BirthDataError,
    DEFAULT_NODE_ASPECTS,
    service,
)

# A calculator turns validated birth data into a StructuredChart. The default
# implementation calls the real engine; tests override it (via FastAPI's
# dependency_overrides) with an offline builder so the full route can run
# without the native Swiss Ephemeris binding.
ChartCalculator = Callable[..., Any]


def build_birth_data(payload: Dict[str, Any]) -> BirthData:
    """Construct the engine's :class:`BirthData` from a validated payload.

    ``payload`` is expected to already have HTTP-level validation applied (field
    presence, types, and numeric ranges) by the request schema. Here we add the
    one check pydantic ranges cannot express — that the year/month/day/time form
    a real calendar moment — and raise the engine's own ``BirthDataError`` if not
    (so it maps to a 422, exactly like the engine's other input errors). Latitude,
    longitude, and ``time_accuracy`` are validated by ``BirthData`` itself.
    """
    try:
        datetime(
            int(payload["year"]),
            int(payload["month"]),
            int(payload["day"]),
            int(payload["hour"]),
            int(payload["minute"]),
            int(payload["second"]),
        )
    except ValueError as exc:
        raise BirthDataError(f"invalid date/time: {exc}") from exc

    return BirthData(
        year=payload["year"],
        month=payload["month"],
        day=payload["day"],
        hour=payload["hour"],
        minute=payload["minute"],
        second=payload["second"],
        latitude=payload["latitude"],
        longitude=payload["longitude"],
        iana_timezone=payload["iana_timezone"],
        time_accuracy=payload.get("time_accuracy", "exact"),
        place_label=payload.get("place_label"),
        fold=payload.get("fold", 0),
    )


def default_calculator(
    birth: BirthData, *, config=None, dasha_levels: int = 2
):
    """Invoke the real engine. ``config=None`` lets the engine read its own
    ``ASTROVA_*`` environment (``CalculationConfig.from_env``), keeping engine
    configuration authoritative and out of the API layer."""
    return service.calculate_chart(birth, config=config, dasha_levels=dasha_levels)


def get_calculator() -> ChartCalculator:
    """FastAPI dependency provider. Overridden in tests with an offline builder."""
    return default_calculator


def compute_report(
    chart: Any,
    *,
    sections: Optional[List[str]] = None,
    vargas: Optional[List[str]] = None,
    node_aspects: str = DEFAULT_NODE_ASPECTS,
    mangal_include_second: bool = True,
    include_nodes_in_moon_yogas: bool = False,
) -> dict:
    """Compose the engine's full report over an already-built chart.

    This is a straight pass-through to ``service.full_report``; the returned
    dict is the engine's frozen report envelope, returned to the client
    verbatim. Gochara (transits) requires a second chart and is intentionally
    not requested here — the engine reports it as ``{"available": false, ...}``,
    which is honest and contract-valid (see README, "Scope").
    """
    return service.full_report(
        chart,
        include=sections,
        vargas=vargas,
        node_aspects=node_aspects,
        mangal_include_second=mangal_include_second,
        include_nodes_in_moon_yogas=include_nodes_in_moon_yogas,
    )
