"""
Vimshottari Dasha — deterministic planetary period timeline.

This is PURE arithmetic over one input (the Moon's sidereal longitude at birth)
plus the birth instant. It contains NO Swiss Ephemeris dependency and NO
interpretation — it computes *when* each planetary period runs, never what it
"means" (that is the reviewed rule engine + AI layer's job).

Conventions (fixed, explicit, and stored with the result — never silently
changed, per Astrova's calculation-integrity rules):

  * System            : Vimshottari (120-year cycle).
  * Lord order         : Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn,
                         Mercury. This is the SAME order that the 27 nakshatra
                         lords cycle through (3 times), which is why the birth
                         Mahadasha is read from the Moon's nakshatra.
  * Period lengths (yr): Ketu 7, Venus 20, Sun 6, Moon 10, Mars 7, Rahu 18,
                         Jupiter 16, Saturn 19, Mercury 17  (sum = 120).
  * Sub-periods        : within any period, the nine sub-lords run in the same
                         order STARTING FROM the period's own lord; a sub-period
                         length is  parent_years * sub_lord_years / 120.
  * Balance at birth   : the Moon has traversed some fraction of its birth
                         nakshatra; that same fraction of the starting lord's
                         Mahadasha is treated as ALREADY ELAPSED at birth.
  * Year length        : DASHA_YEAR_DAYS days per dasha-year. Default 365.25
                         (Julian year), the value used by mainstream Vedic
                         software. This is a genuine convention choice (some
                         traditions use a 360-day "savana" year); it is a
                         parameter and is echoed in the output so a chart is
                         always reproducible.

The lord order and lengths are cross-checked against vedic_math.NAKSHATRAS at
import time so the two modules can never drift apart.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from .errors import BirthDataError
from . import vedic_math as vm

# --------------------------------------------------------------------------- #
# Fixed Vimshottari constants
# --------------------------------------------------------------------------- #
VIMSHOTTARI_ORDER: Tuple[str, ...] = (
    "ketu", "venus", "sun", "moon", "mars", "rahu", "jupiter", "saturn", "mercury",
)

VIMSHOTTARI_YEARS = {
    "ketu": 7.0, "venus": 20.0, "sun": 6.0, "moon": 10.0, "mars": 7.0,
    "rahu": 18.0, "jupiter": 16.0, "saturn": 19.0, "mercury": 17.0,
}

TOTAL_YEARS = 120.0
DASHA_YEAR_DAYS = 365.25  # documented default; configurable per call

# --- integrity guards: fail at import if the domain data is inconsistent ---- #
assert abs(sum(VIMSHOTTARI_YEARS.values()) - TOTAL_YEARS) < 1e-9, \
    "Vimshottari period lengths must sum to 120 years"
assert set(VIMSHOTTARI_YEARS) == set(VIMSHOTTARI_ORDER), \
    "Vimshottari order/lengths lord sets disagree"
# The nakshatra lord cycle MUST equal the Vimshottari order (repeated 3x).
assert tuple(n[2] for n in vm.NAKSHATRAS) == VIMSHOTTARI_ORDER * 3, \
    "vedic_math.NAKSHATRAS lord cycle disagrees with VIMSHOTTARI_ORDER"


# --------------------------------------------------------------------------- #
# Output structure
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class DashaPeriod:
    """One period at any level of the Vimshottari tree.

    level: 1 = Mahadasha, 2 = Antardasha, 3 = Pratyantardasha.
    sub_periods holds the next level down (empty if not expanded)."""
    lord: str
    level: int
    start_iso: str
    end_iso: str
    duration_years: float
    sub_periods: Tuple["DashaPeriod", ...] = ()

    def to_dict(self) -> dict:
        # Explicit recursive serializer (not dataclasses.asdict): keeps
        # sub_periods as JSON-style lists — consistent with the rest of the
        # contract and with chart_to_json output — instead of tuples.
        return {
            "lord": self.lord,
            "level": self.level,
            "start_iso": self.start_iso,
            "end_iso": self.end_iso,
            "duration_years": self.duration_years,
            "sub_periods": [s.to_dict() for s in self.sub_periods],
        }


@dataclass(frozen=True)
class ActiveDasha:
    """The chain of periods active at a given instant, plus time remaining."""
    at_iso: str
    maha: Optional[DashaPeriod]
    antar: Optional[DashaPeriod]
    pratyantar: Optional[DashaPeriod]
    remaining_days_maha: Optional[float]
    remaining_days_antar: Optional[float]
    remaining_days_pratyantar: Optional[float]

    def to_dict(self) -> dict:
        # Compact chain summary: the active Maha/Antar/Pratyantar WITHOUT their
        # (large) sub_periods, plus remaining time at each level.
        def compact(p: Optional["DashaPeriod"]) -> Optional[dict]:
            if p is None:
                return None
            d = p.to_dict()
            d.pop("sub_periods", None)
            return d

        return {
            "at_iso": self.at_iso,
            "maha": compact(self.maha),
            "antar": compact(self.antar),
            "pratyantar": compact(self.pratyantar),
            "remaining_days_maha": self.remaining_days_maha,
            "remaining_days_antar": self.remaining_days_antar,
            "remaining_days_pratyantar": self.remaining_days_pratyantar,
        }


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
LEVEL_NAME = {1: "mahadasha", 2: "antardasha", 3: "pratyantardasha"}


def _as_utc(dt: datetime) -> datetime:
    """Treat naive datetimes as UTC; convert aware datetimes to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _years_to_delta(years: float, year_days: float) -> timedelta:
    return timedelta(days=years * year_days)


def _sequence_from(lord: str) -> List[str]:
    """The nine lords in Vimshottari order, starting from `lord`."""
    i = VIMSHOTTARI_ORDER.index(lord)
    return [VIMSHOTTARI_ORDER[(i + k) % 9] for k in range(9)]


def starting_dasha(moon_longitude: float) -> Tuple[str, float, float]:
    """From the Moon's sidereal longitude return
    (starting_maha_lord, elapsed_years_at_birth, balance_years_at_birth)."""
    lon = vm.normalize_longitude(moon_longitude)
    nak_idx = vm.nakshatra_index(lon)                 # 0..26
    lord = VIMSHOTTARI_ORDER[nak_idx % 9]
    pos_in_nak = lon - nak_idx * vm.NAKSHATRA_ARC      # 0 .. 13.333
    fraction_traversed = pos_in_nak / vm.NAKSHATRA_ARC  # 0 .. 1
    full = VIMSHOTTARI_YEARS[lord]
    elapsed = fraction_traversed * full
    balance = full - elapsed
    return lord, elapsed, balance


# --------------------------------------------------------------------------- #
# Tree construction
# --------------------------------------------------------------------------- #
def _build_level(
    lord: str,
    level_years: float,
    period_start: datetime,
    level: int,
    max_level: int,
    year_days: float,
) -> DashaPeriod:
    """Recursively build a period and (if level < max_level) its sub-periods.

    Sub-period boundaries are computed as absolute offsets from `period_start`
    using cumulative years, so there is no timedelta-accumulation drift and the
    final sub-period end lands exactly on the parent end."""
    period_end = period_start + _years_to_delta(level_years, year_days)

    subs: Tuple[DashaPeriod, ...] = ()
    if level < max_level:
        built: List[DashaPeriod] = []
        cumulative = 0.0
        for sub_lord in _sequence_from(lord):
            sub_years = level_years * VIMSHOTTARI_YEARS[sub_lord] / TOTAL_YEARS
            sub_start = period_start + _years_to_delta(cumulative, year_days)
            built.append(
                _build_level(sub_lord, sub_years, sub_start, level + 1, max_level, year_days)
            )
            cumulative += sub_years
        subs = tuple(built)

    return DashaPeriod(
        lord=lord,
        level=level,
        start_iso=period_start.isoformat(),
        end_iso=period_end.isoformat(),
        duration_years=level_years,
        sub_periods=subs,
    )


def build_vimshottari(
    birth_dt: datetime,
    moon_longitude: float,
    *,
    year_days: float = DASHA_YEAR_DAYS,
    levels: int = 3,
    mahadashas: int = 9,
) -> List[DashaPeriod]:
    """Build the Vimshottari Mahadasha sequence (each with Antardashas and,
    by default, Pratyantardashas) for a birth.

    birth_dt        : the birth instant (UTC recommended; naive treated as UTC).
    moon_longitude  : sidereal longitude of the Moon at birth, degrees.
    year_days       : days per dasha-year (default 365.25).
    levels          : 1=maha only, 2=+antar, 3=+pratyantar.
    mahadashas      : how many Mahadashas to emit (9 = one full 120y cycle from
                      the birth lord; use 18 to span into the next cycle).
    """
    if not (1 <= levels <= 3):
        raise BirthDataError("levels must be 1, 2, or 3")
    if year_days <= 0:
        raise BirthDataError("year_days must be positive")
    if mahadashas < 1:
        raise BirthDataError("mahadashas must be >= 1")

    birth_dt = _as_utc(birth_dt)
    start_lord, elapsed_years, _balance = starting_dasha(moon_longitude)

    # The first Mahadasha began `elapsed_years` BEFORE birth.
    first_start = birth_dt - _years_to_delta(elapsed_years, year_days)

    periods: List[DashaPeriod] = []
    seq_index = VIMSHOTTARI_ORDER.index(start_lord)
    cursor = first_start
    for k in range(mahadashas):
        lord = VIMSHOTTARI_ORDER[(seq_index + k) % 9]
        maha_years = VIMSHOTTARI_YEARS[lord]
        period = _build_level(lord, maha_years, cursor, 1, levels, year_days)
        periods.append(period)
        cursor = cursor + _years_to_delta(maha_years, year_days)
    return periods


# --------------------------------------------------------------------------- #
# Querying
# --------------------------------------------------------------------------- #
def _contains(period: DashaPeriod, at: datetime) -> bool:
    return period.start_iso <= at.isoformat() < period.end_iso


def find_active(periods: List[DashaPeriod], at_dt: datetime) -> ActiveDasha:
    """Return the Maha/Antar/Pratyantar active at `at_dt`, with remaining time.

    Levels that were not built (or that `at_dt` falls outside of) are None."""
    at = _as_utc(at_dt)
    at_iso = at.isoformat()

    def remaining_days(p: Optional[DashaPeriod]) -> Optional[float]:
        if p is None:
            return None
        end = datetime.fromisoformat(p.end_iso)
        return max(0.0, (end - at).total_seconds() / 86400.0)

    maha = next((p for p in periods if _contains(p, at)), None)
    antar = None
    prati = None
    if maha is not None and maha.sub_periods:
        antar = next((s for s in maha.sub_periods if _contains(s, at)), None)
        if antar is not None and antar.sub_periods:
            prati = next((s for s in antar.sub_periods if _contains(s, at)), None)

    return ActiveDasha(
        at_iso=at_iso,
        maha=maha,
        antar=antar,
        pratyantar=prati,
        remaining_days_maha=remaining_days(maha),
        remaining_days_antar=remaining_days(antar),
        remaining_days_pratyantar=remaining_days(prati),
    )


def conventions() -> dict:
    """The exact Vimshottari conventions used — stored with every chart so the
    result is reproducible and never silently changed."""
    return {
        "system": "vimshottari",
        "total_years": TOTAL_YEARS,
        "order": list(VIMSHOTTARI_ORDER),
        "years": dict(VIMSHOTTARI_YEARS),
        "year_days": DASHA_YEAR_DAYS,
        "balance_basis": "moon_nakshatra_fraction",
    }
