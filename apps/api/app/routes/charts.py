"""The chart calculation endpoint: ``POST /api/v1/charts``.

Flow (and nothing more):

    validated ChartRequest
        → build_birth_data  (→ engine BirthData; 422 on bad input)
        → calculator        (→ engine.calculate_chart; the ONLY calculation)
        → compute_report    (→ engine.full_report; returns its envelope verbatim)

The route performs **no astrology calculation** and defines **no response
format** of its own. It also contains no error handling: engine exceptions
propagate to the application-level handlers in ``app.main``, which map the
engine's error taxonomy to HTTP status codes without leaking internals.

The ``calculator`` is injected via ``Depends(get_calculator)`` so tests can
override it with an offline chart builder and exercise this whole path without
the native Swiss Ephemeris binding present.
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends

from ..engine_bridge import DEFAULT_NODE_ASPECTS
from ..schemas.charts import ChartRequest
from ..schemas.errors import ErrorResponse
from ..services.astrology import (
    ChartCalculator,
    build_birth_data,
    compute_report,
    get_calculator,
)

router = APIRouter(tags=["charts"])

_ENGINE_ENVELOPE_DESCRIPTION = (
    "The engine's frozen composite-report envelope: `report_version`, "
    "`conventions`, `chart`, `sections`, `highlights`, and `verification`. This "
    "is returned verbatim from the engine and is governed by its `report_contract` "
    "(mirrored by `@astrova/core`); see docs/DATA_MODEL.md."
)


@router.post(
    "/charts",
    summary="Calculate a Vedic astrology chart and composite report",
    response_model=None,  # response is the engine's dynamic envelope, not a local model
    responses={
        200: {"description": _ENGINE_ENVELOPE_DESCRIPTION},
        422: {"model": ErrorResponse, "description": "Invalid or incomplete birth data / options."},
        500: {"model": ErrorResponse, "description": "Engine calculation or internal error."},
        503: {"model": ErrorResponse, "description": "Engine unavailable or not provisioned on the server."},
    },
)
def create_chart(
    payload: ChartRequest,
    calculator: ChartCalculator = Depends(get_calculator),
) -> Dict[str, Any]:
    """Validate input, invoke the engine, and return its report envelope."""
    birth = build_birth_data(payload.birth.model_dump())

    options = payload.options
    chart = calculator(
        birth,
        dasha_levels=(options.dasha_levels if options else 2),
    )

    return compute_report(
        chart,
        sections=(options.sections if options else None),
        vargas=(options.vargas if options else None),
        node_aspects=(options.node_aspects if options else DEFAULT_NODE_ASPECTS),
        mangal_include_second=(options.mangal_include_second if options else True),
        include_nodes_in_moon_yogas=(
            options.include_nodes_in_moon_yogas if options else False
        ),
    )
