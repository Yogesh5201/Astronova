"""
Local civil time -> UTC, honouring HISTORICAL timezone & DST rules.

Uses the stdlib `zoneinfo`, backed by the IANA database (the `tzdata` package is
required on Windows). The birthplace's IANA zone id is resolved upstream by
geocoding; this module performs the deterministic conversion and reports DST
edge conditions (ambiguous "fall-back" times, non-existent "spring-forward"
times) instead of hiding them.

No Swiss Ephemeris dependency — fully unit-testable offline.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .errors import TimezoneResolutionError, BirthDataError


@dataclass(frozen=True)
class ResolvedTime:
    """Result of a local->UTC conversion, with provenance for debug mode."""

    local_iso: str          # the civil wall-clock time as given
    iana_timezone: str
    utc_iso: str            # the resulting UTC instant
    utc_offset_hours: float  # offset applied (e.g. +5.5 for IST)
    tzname: str             # e.g. "IST", "EDT"
    fold: int               # 0/1 which side of an ambiguous time was used
    is_ambiguous: bool      # true during DST "fall-back" overlap
    is_nonexistent: bool    # true during DST "spring-forward" gap

    def to_dict(self) -> dict:
        return asdict(self)


def resolve_zone(iana_timezone: str) -> ZoneInfo:
    try:
        return ZoneInfo(iana_timezone)
    except ZoneInfoNotFoundError as exc:
        raise TimezoneResolutionError(
            f"Timezone {iana_timezone!r} not found. On Windows ensure the "
            f"`tzdata` package is installed (pip install tzdata)."
        ) from exc
    except Exception as exc:  # noqa: BLE001 - surface anything as a clear error
        raise TimezoneResolutionError(
            f"Could not resolve timezone {iana_timezone!r}: {exc}"
        ) from exc


def _is_nonexistent(dt: datetime) -> bool:
    """True if the wall time falls in a spring-forward gap (never occurred)."""
    return dt != dt.astimezone(timezone.utc).astimezone(dt.tzinfo)


def _is_ambiguous(dt: datetime) -> bool:
    """True if the wall time occurs twice (fall-back overlap)."""
    if _is_nonexistent(dt):
        return False
    return dt.replace(fold=1).utcoffset() != dt.replace(fold=0).utcoffset()


def local_to_utc(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int = 0,
    second: int = 0,
    *,
    iana_timezone: str,
    fold: int = 0,
) -> ResolvedTime:
    """
    Convert a local civil date/time in `iana_timezone` to a UTC instant.

    `fold` selects which occurrence of an ambiguous local time to use
    (0 = first/DST, 1 = second/standard), per PEP 495.
    """
    if fold not in (0, 1):
        raise BirthDataError("fold must be 0 or 1")

    zone = resolve_zone(iana_timezone)
    try:
        local_dt = datetime(year, month, day, hour, minute, second, tzinfo=zone, fold=fold)
    except ValueError as exc:
        raise BirthDataError(f"Invalid local date/time: {exc}") from exc

    utc_dt = local_dt.astimezone(timezone.utc)
    offset = local_dt.utcoffset()
    offset_hours = offset.total_seconds() / 3600.0 if offset else 0.0

    return ResolvedTime(
        local_iso=local_dt.replace(tzinfo=None).isoformat(),
        iana_timezone=iana_timezone,
        utc_iso=utc_dt.isoformat(),
        utc_offset_hours=offset_hours,
        tzname=local_dt.tzname() or "",
        fold=fold,
        is_ambiguous=_is_ambiguous(local_dt),
        is_nonexistent=_is_nonexistent(local_dt),
    )
