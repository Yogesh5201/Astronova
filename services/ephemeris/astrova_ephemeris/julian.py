"""
Julian Day from a UTC datetime (proleptic Gregorian).

Julian Day is calendar arithmetic, not astronomy, so a pure implementation is
appropriate and standard. Swiss Ephemeris' own `swe.julday(...)` remains the
authoritative value used by the engine; this function is (a) a swisseph-free
path for the offline-testable layers and (b) a CROSS-CHECK that the verify
script asserts against `swe.julday` (they must agree to ~1e-6 day).

Reference epoch check: 2000-01-01 12:00:00 UTC == JD 2451545.0 (validated).
"""

from __future__ import annotations

from datetime import datetime, timezone

from .errors import BirthDataError


def decimal_hours(dt: datetime) -> float:
    """UT decimal hours of `dt` (must be UTC-aware)."""
    return dt.hour + dt.minute / 60.0 + dt.second / 3600.0 + dt.microsecond / 3.6e9


def julian_day_ut(dt_utc: datetime) -> float:
    """
    Julian Day (UT) for a UTC-aware datetime, proleptic Gregorian calendar
    (matching Swiss Ephemeris GREG_CAL).
    """
    if dt_utc.tzinfo is None:
        raise BirthDataError("julian_day_ut requires a timezone-aware UTC datetime")
    dt_utc = dt_utc.astimezone(timezone.utc)

    year = dt_utc.year
    month = dt_utc.month
    day = dt_utc.day + decimal_hours(dt_utc) / 24.0

    if month <= 2:
        year -= 1
        month += 12

    a = year // 100
    b = 2 - a + a // 4  # Gregorian correction
    return (
        int(365.25 * (year + 4716))
        + int(30.6001 * (month + 1))
        + day
        + b
        - 1524.5
    )
