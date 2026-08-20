"""
Language-neutral data contract for Astrova charts.

This is the boundary between the calculation world and everything downstream
(the React Native app, the AI interpretation layer, localization). It contains
ONLY calculated facts — never interpretation and never localized prose. The AI
receives an instance of `StructuredChart` and must not invent values absent
from it (Astrova requirements #8, #9, #10).

Pure dataclasses, no Swiss Ephemeris import.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import List, Optional

from .errors import BirthDataError


# --------------------------------------------------------------------------- #
# Input
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class BirthData:
    year: int
    month: int
    day: int
    hour: int
    minute: int
    second: int
    latitude: float                 # degrees, +N / -S
    longitude: float                # degrees, +E / -W
    iana_timezone: str              # e.g. "Asia/Kolkata" (resolved by geocoding upstream)
    time_accuracy: str = "exact"    # "exact" | "approximate" | "unknown"
    place_label: Optional[str] = None  # human-readable, purely for echo/debug
    fold: int = 0                   # DST ambiguity selector (PEP 495)

    def __post_init__(self) -> None:
        if not (-90.0 <= self.latitude <= 90.0):
            raise BirthDataError(f"latitude out of range: {self.latitude}")
        if not (-180.0 <= self.longitude <= 180.0):
            raise BirthDataError(f"longitude out of range: {self.longitude}")
        if self.time_accuracy not in ("exact", "approximate", "unknown"):
            raise BirthDataError(f"invalid time_accuracy: {self.time_accuracy!r}")

    def to_dict(self) -> dict:
        return asdict(self)


# --------------------------------------------------------------------------- #
# Output building blocks
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class SignPlacement:
    number: int
    name: str
    sanskrit: str
    lord: str
    degree_in_sign: float


@dataclass(frozen=True)
class NakshatraPlacement:
    number: int
    name: str
    lord: str
    deity: str
    symbol: str
    pada: int
    degree_in_nakshatra: float


@dataclass(frozen=True)
class PlanetPosition:
    body_id: str
    display: str
    sidereal_longitude: float       # full precision retained internally
    latitude: float
    distance_au: float
    speed_longitude: float          # deg/day; <0 => retrograde
    retrograde: bool
    sign: SignPlacement
    nakshatra: NakshatraPlacement
    house: Optional[int] = None     # 1..12, assigned from ascendant


@dataclass(frozen=True)
class Angle:
    sidereal_longitude: float
    sign: SignPlacement
    nakshatra: NakshatraPlacement


@dataclass(frozen=True)
class HouseCusp:
    house: int                      # 1..12
    sidereal_longitude: float
    sign_number: int


@dataclass(frozen=True)
class CalculationMeta:
    """Everything needed to reproduce the chart bit-for-bit + debug it."""
    config: dict                    # CalculationConfig.to_dict()
    ayanamsha_name: str
    ayanamsha_value_deg: float
    julian_day_ut: float
    julian_day_crosscheck: float    # from pure julian.py; must match julian_day_ut
    utc_iso: str
    local_iso: str
    iana_timezone: str
    utc_offset_hours: float
    tzname: str
    dst_ambiguous: bool
    dst_nonexistent: bool
    swe_flags: int                  # exact flags passed to swe.calc_ut
    ephemeris_actually_used: str    # "swieph" | "moshier" | "jpl" (as reported by swe)
    swiss_ephemeris_version: str
    pyswisseph_version: str


@dataclass(frozen=True)
class StructuredChart:
    birth: dict                     # BirthData.to_dict()
    meta: CalculationMeta
    ascendant: Angle
    midheaven: Angle
    planets: List[PlanetPosition] = field(default_factory=list)
    houses: List[HouseCusp] = field(default_factory=list)
    # Derived timelines (pure, non-astronomical). Optional so a bare positional
    # chart is still valid. `dashas` is the serialized Vimshottari timeline
    # (see dasha.py): {conventions, mahadashas:[...]}. It is a plain dict, not a
    # typed node, so the contract stays dependency-light and serialization-only.
    dashas: Optional[dict] = None

    def to_dict(self) -> dict:
        return asdict(self)
