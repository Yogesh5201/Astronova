"""Request schema for ``POST /api/v1/charts``.

``ChartRequest`` = the required birth data plus an optional ``options`` block.
Every option mirrors a real keyword of the engine's ``service.full_report`` /
``calculate_chart`` (see ``services/ephemeris/astrova_ephemeris/service.py``);
none are invented. The option vocabularies (which report sections exist, the
Shodasavarga keys, the node-aspect choices) are imported **from the engine** and
validated against it, so this schema can never drift from what the engine
accepts.

There is deliberately **no response schema** here. The response is the engine's
own frozen report envelope (``report_version``, ``conventions``, ``chart``,
``sections``, ``highlights``, ``verification``), governed by the engine's
``report_contract`` and mirrored by ``@astrova/core``. Re-declaring it here would
create a second, drift-prone contract — exactly what the design forbids.
"""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

# The authoritative vocabularies come from the engine, never hard-coded here.
from ..engine_bridge import (
    DEFAULT_NODE_ASPECTS,
    DERIVED_SECTIONS,
    NODE_ASPECT_CHOICES,
    SHODASAVARGA,
)
from .birth import BirthDataIn


class ChartOptions(BaseModel):
    """Optional knobs, each a pass-through to the engine's own parameters."""

    model_config = ConfigDict(extra="forbid")

    sections: Optional[List[str]] = Field(
        None,
        description=(
            "Subset of derived report sections to compute. Omit for all. "
            f"Allowed: {', '.join(DERIVED_SECTIONS)}."
        ),
    )
    vargas: Optional[List[str]] = Field(
        None,
        description=(
            "Subset of divisional charts for the 'vargas' section. Omit for the "
            f"full Shodasavarga. Allowed: {', '.join(SHODASAVARGA)}."
        ),
    )
    node_aspects: str = Field(
        DEFAULT_NODE_ASPECTS,
        description=(
            "Rahu/Ketu aspect convention. "
            f"Allowed: {', '.join(NODE_ASPECT_CHOICES)}."
        ),
    )
    mangal_include_second: bool = Field(
        True,
        description="Whether Mangal Dosha detection includes the 2nd house.",
    )
    include_nodes_in_moon_yogas: bool = Field(
        False,
        description="Whether Rahu/Ketu count for Moon-based (Sunapha/etc.) yogas.",
    )
    dasha_levels: int = Field(
        2,
        ge=0,
        le=3,
        description=(
            "Vimshottari timeline depth: 0=skip, 1=Mahadasha, 2=+Antardasha, "
            "3=+Pratyantardasha."
        ),
    )

    @field_validator("sections")
    @classmethod
    def _check_sections(cls, value):
        if value is None:
            return value
        normalized = []
        unknown = []
        for item in value:
            key = str(item).strip().lower()
            if key in DERIVED_SECTIONS:
                normalized.append(key)
            else:
                unknown.append(str(item))
        if unknown:
            raise ValueError(
                "unknown report section(s): "
                + ", ".join(unknown)
                + "; allowed: "
                + ", ".join(DERIVED_SECTIONS)
            )
        return normalized

    @field_validator("vargas")
    @classmethod
    def _check_vargas(cls, value):
        if value is None:
            return value
        normalized = []
        unknown = []
        for item in value:
            key = str(item).strip().upper()
            if key in SHODASAVARGA:
                normalized.append(key)
            else:
                unknown.append(str(item))
        if unknown:
            raise ValueError(
                "unknown varga(s): "
                + ", ".join(unknown)
                + "; allowed: "
                + ", ".join(SHODASAVARGA)
            )
        return normalized

    @field_validator("node_aspects")
    @classmethod
    def _check_node_aspects(cls, value):
        if value not in NODE_ASPECT_CHOICES:
            raise ValueError(
                f"invalid node_aspects {value!r}; allowed: "
                + ", ".join(NODE_ASPECT_CHOICES)
            )
        return value


class ChartRequest(BaseModel):
    """The full request body for ``POST /api/v1/charts``."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "birth": {
                        "year": 1990,
                        "month": 1,
                        "day": 1,
                        "hour": 12,
                        "minute": 0,
                        "second": 0,
                        "latitude": 28.6139,
                        "longitude": 77.2090,
                        "iana_timezone": "Asia/Kolkata",
                        "time_accuracy": "exact",
                        "place_label": "New Delhi, India",
                    }
                }
            ]
        },
    )

    birth: BirthDataIn
    options: Optional[ChartOptions] = None
