"""Request schema for birth data — a 1:1 mirror of the engine's ``BirthData``.

Every field here corresponds to a field the engine's ``BirthData`` dataclass
actually accepts (see ``services/ephemeris/astrova_ephemeris/contract.py`` and
``docs/DATA_MODEL.md`` §1). No extra fields are invented, and ``extra="forbid"``
rejects unknown keys so a client typo is a clear 422 rather than a silently
ignored field.

The numeric ``Field`` bounds provide fast, well-documented HTTP-level validation.
The remaining input rules the engine owns (latitude/longitude range,
``time_accuracy`` vocabulary, and full calendar validity) are enforced by
``BirthData`` construction and ``build_birth_data`` — so validation is never
duplicated in a way that could drift from the engine.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class BirthDataIn(BaseModel):
    """Birth moment and place. Timezone is an IANA name resolved upstream."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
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
            ]
        },
    )

    # datetime supports years 1..9999; bounding here yields a clean field error
    # instead of a calendar error deeper in the stack.
    year: int = Field(..., ge=1, le=9999, description="Gregorian year (1–9999).")
    month: int = Field(..., ge=1, le=12, description="Month, 1–12.")
    day: int = Field(..., ge=1, le=31, description="Day of month, 1–31.")
    hour: int = Field(..., ge=0, le=23, description="Local hour, 0–23 (24h clock).")
    minute: int = Field(..., ge=0, le=59, description="Local minute, 0–59.")
    second: int = Field(0, ge=0, le=59, description="Local second, 0–59.")

    latitude: float = Field(
        ..., ge=-90.0, le=90.0, description="Degrees, +North / −South (−90…90)."
    )
    longitude: float = Field(
        ..., ge=-180.0, le=180.0, description="Degrees, +East / −West (−180…180)."
    )
    iana_timezone: str = Field(
        ...,
        min_length=1,
        description="IANA timezone name, e.g. 'Asia/Kolkata'.",
        examples=["Asia/Kolkata"],
    )

    time_accuracy: Literal["exact", "approximate", "unknown"] = Field(
        "exact",
        description="How precisely the birth time is known.",
    )
    place_label: Optional[str] = Field(
        None,
        max_length=200,
        description="Human-readable place label; echoed back for debugging only.",
    )
    fold: int = Field(
        0,
        ge=0,
        le=1,
        description="DST-ambiguity selector (PEP 495): 0 = earlier, 1 = later.",
    )
