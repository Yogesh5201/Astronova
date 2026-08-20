"""
Chart invariants — hard truths every computed chart must satisfy.

These are property checks, not interpretation. The engine runs them after
building a chart; the test-suite runs them as property/invariant tests. A
violation raises `ChartValidationError` and the chart is rejected — we never
emit a chart that fails its own invariants (Astrova requirements #28, #29).

Pure module, no Swiss Ephemeris import.
"""

from __future__ import annotations

from typing import List

from .errors import ChartValidationError
from . import vedic_math as vm

LONGITUDE_TOL = 1e-6
NODE_OPPOSITION_TOL = 1e-6
JD_CROSSCHECK_TOL = 1e-6  # days


def in_longitude_range(lon: float) -> bool:
    return 0.0 <= lon < 360.0


def _check(cond: bool, msg: str, issues: List[str]) -> None:
    if not cond:
        issues.append(msg)


def validate_structured_chart(chart, config) -> None:
    """Raise ChartValidationError if `chart` violates any invariant."""
    issues: List[str] = []

    # --- angles -----------------------------------------------------------
    _check(in_longitude_range(chart.ascendant.sidereal_longitude),
           f"ascendant longitude out of range: {chart.ascendant.sidereal_longitude}", issues)
    _check(in_longitude_range(chart.midheaven.sidereal_longitude),
           f"midheaven longitude out of range: {chart.midheaven.sidereal_longitude}", issues)

    # --- planets ----------------------------------------------------------
    by_id = {}
    for p in chart.planets:
        by_id[p.body_id] = p
        _check(in_longitude_range(p.sidereal_longitude),
               f"{p.body_id} longitude out of range: {p.sidereal_longitude}", issues)
        _check(1 <= p.sign.number <= 12,
               f"{p.body_id} sign number invalid: {p.sign.number}", issues)
        _check(p.sign.number == vm.sign_index(p.sidereal_longitude) + 1,
               f"{p.body_id} sign number inconsistent with longitude", issues)
        _check(1 <= p.nakshatra.number <= 27,
               f"{p.body_id} nakshatra number invalid: {p.nakshatra.number}", issues)
        _check(1 <= p.nakshatra.pada <= 4,
               f"{p.body_id} pada invalid: {p.nakshatra.pada}", issues)
        _check(p.nakshatra.number == vm.nakshatra_index(p.sidereal_longitude) + 1,
               f"{p.body_id} nakshatra inconsistent with longitude", issues)
        if p.house is not None:
            _check(1 <= p.house <= 12, f"{p.body_id} house invalid: {p.house}", issues)

    # --- Rahu/Ketu opposition --------------------------------------------
    if "rahu" in by_id and "ketu" in by_id:
        diff = (by_id["ketu"].sidereal_longitude - by_id["rahu"].sidereal_longitude) % 360.0
        _check(abs(diff - 180.0) <= NODE_OPPOSITION_TOL,
               f"Ketu is not exactly opposite Rahu (diff={diff:.9f}°)", issues)

    # --- houses -----------------------------------------------------------
    _check(len(chart.houses) == 12, f"expected 12 house cusps, got {len(chart.houses)}", issues)
    nums = sorted(h.house for h in chart.houses)
    _check(nums == list(range(1, 13)), f"house numbers must be 1..12 exactly once, got {nums}", issues)
    for h in chart.houses:
        _check(in_longitude_range(h.sidereal_longitude),
               f"house {h.house} cusp longitude out of range: {h.sidereal_longitude}", issues)

    # --- reproducibility / meta ------------------------------------------
    _check(abs(chart.meta.julian_day_ut - chart.meta.julian_day_crosscheck) <= JD_CROSSCHECK_TOL,
           (f"Julian Day mismatch: swe={chart.meta.julian_day_ut} vs "
            f"crosscheck={chart.meta.julian_day_crosscheck}"), issues)
    _check(chart.meta.ephemeris_actually_used == config.ephemeris_mode,
           (f"ephemeris silently changed: configured {config.ephemeris_mode!r}, "
            f"used {chart.meta.ephemeris_actually_used!r}"), issues)
    _check(0.0 <= chart.meta.ayanamsha_value_deg <= 40.0,
           f"ayanamsha value implausible: {chart.meta.ayanamsha_value_deg}", issues)

    if issues:
        raise ChartValidationError("Chart failed invariants:\n  - " + "\n  - ".join(issues))
