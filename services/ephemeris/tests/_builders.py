"""
Test helpers to construct a fully-valid StructuredChart WITHOUT Swiss Ephemeris.

These builders let the invariant tests run offline: they assemble contract
objects whose sign/nakshatra fields are derived by the real vedic_math code, so
a chart built here is internally consistent by construction. Tests then use
dataclasses.replace(...) to introduce a single defect and assert the invariant
checker rejects it.

Underscore-prefixed so `unittest` discovery (pattern test*.py) skips this file.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import vedic_math as vm
from astrova_ephemeris.config import CalculationConfig
from astrova_ephemeris.contract import (
    Angle,
    CalculationMeta,
    HouseCusp,
    PlanetPosition,
    SignPlacement,
    NakshatraPlacement,
    StructuredChart,
)


def make_sign(lon: float) -> SignPlacement:
    return SignPlacement(**vm.rashi(lon))


def make_nak(lon: float) -> NakshatraPlacement:
    return NakshatraPlacement(**vm.nakshatra(lon))


def make_angle(lon: float) -> Angle:
    lon = vm.normalize_longitude(lon)
    return Angle(sidereal_longitude=lon, sign=make_sign(lon), nakshatra=make_nak(lon))


def house_of(lon: float, asc_lon: float) -> int:
    """Whole-sign house number (1..12) of `lon` given the ascendant longitude."""
    return ((vm.sign_index(lon) - vm.sign_index(asc_lon)) % 12) + 1


def make_planet(body_id: str, display: str, lon: float,
                *, asc_lon: float | None = None, speed: float = 1.0) -> PlanetPosition:
    lon = vm.normalize_longitude(lon)
    return PlanetPosition(
        body_id=body_id,
        display=display,
        sidereal_longitude=lon,
        latitude=0.0,
        distance_au=1.0,
        speed_longitude=speed,
        retrograde=speed < 0,
        sign=make_sign(lon),
        nakshatra=make_nak(lon),
        house=None if asc_lon is None else house_of(lon, asc_lon),
    )


def make_houses(asc_lon: float) -> list[HouseCusp]:
    asc_idx = vm.sign_index(asc_lon)
    houses = []
    for n in range(1, 13):
        idx = (asc_idx + n - 1) % 12
        houses.append(HouseCusp(house=n, sidereal_longitude=idx * 30.0, sign_number=idx + 1))
    return houses


def make_meta(config: CalculationConfig, *, jd: float = 2447892.770833,
              ayan: float = 23.7, used: str | None = None) -> CalculationMeta:
    used = used or config.ephemeris_mode
    return CalculationMeta(
        config=config.to_dict(),
        ayanamsha_name=config.ayanamsha,
        ayanamsha_value_deg=ayan,
        julian_day_ut=jd,
        julian_day_crosscheck=jd,
        utc_iso="1990-01-01T06:30:00+00:00",
        local_iso="1990-01-01T12:00:00",
        iana_timezone="Asia/Kolkata",
        utc_offset_hours=5.5,
        tzname="IST",
        dst_ambiguous=False,
        dst_nonexistent=False,
        swe_flags=65538,
        ephemeris_actually_used=used,
        swiss_ephemeris_version="2.10",
        pyswisseph_version="2.10.3.2",
    )


def build_valid_chart(config: CalculationConfig | None = None, *,
                      asc_lon: float = 100.0, rahu_lon: float = 50.0,
                      jd: float = 2447892.770833, ayan: float = 23.7,
                      used: str | None = None) -> StructuredChart:
    config = config or CalculationConfig()
    planet_specs = [
        ("sun", "Sun", 280.0),
        ("moon", "Moon", 45.0),
        ("mars", "Mars", 120.0),
        ("jupiter", "Jupiter", 200.0),
        ("saturn", "Saturn", 300.0),
        ("rahu", "Rahu", rahu_lon),
        ("ketu", "Ketu", (rahu_lon + 180.0) % 360.0),
    ]
    planets = [make_planet(bid, disp, lon, asc_lon=asc_lon) for bid, disp, lon in planet_specs]
    return StructuredChart(
        birth={},
        meta=make_meta(config, jd=jd, ayan=ayan, used=used),
        ascendant=make_angle(asc_lon),
        midheaven=make_angle(10.0),
        planets=planets,
        houses=make_houses(asc_lon),
    )
