"""
Command-line entry points for the Astrova ephemeris service.

Eleven commands. Every one needs a real chart, so each HARD-FAILS (never
fabricates/approximates) when Swiss Ephemeris or its data files are unavailable:

    verify   — real Swiss Ephemeris smoke test over the minimal body set;
               the ONLY signal that the astronomy engine "works".
    inspect  — dump the full deterministic pipeline for arbitrary birth data
               (Astrova debug-mode requirement).
    dasha    — Vimshottari planetary-period timeline derived from the Moon.
    varga    — divisional-chart (Shodasavarga) sign placements for every body.
    aspects  — graha drishti (planetary aspects): which signs/houses/bodies
               each graha aspects, whole-sign.
    dignities — classical dignities (exalted/debilitated/moolatrikona/own/
               friend/neutral/enemy sign) + the five-fold relationship matrix.
    ashtakavarga — the bindu (benefic-point) tables: each planet's
               Bhinnashtakavarga and the combined Sarvashtakavarga.
    gochara  — transits: how the current sky sits relative to the natal Moon
               (or Lagna), with favorable-house, Vedha, and Ashtakavarga
               transit-strength verdicts.
    shadbala — six-fold planetary strength (Sthana/Dig/Kala/Cheshta/Naisargika/
               Drik) in virupas, per graha, with an honest incomplete-total.
    yogas    — classical yoga/dosha PATTERN detection (Pancha-Mahapurusha,
               Gaja-Kesari, Manglik, Kaal-Sarp, …): structural presence only,
               never interpretation; disputed definitions flagged.
    report   — the composite capstone: runs every applicable engine above over
               one chart (plus, with --with-transits, gochara) and emits one
               structured document with an aggregated integrity/verification
               block. Pure composition — adds no astronomical data, no
               interpretation; the exact input the AI layer will consume.

The logic lives here (inside the package) so it works identically whether
invoked as an installed console script (`astrova-verify`), as a module
(`python -m astrova_ephemeris verify`), or via the thin scripts/ shims
(`python scripts/verify_engine.py`).

This module performs NO Swiss Ephemeris import itself; that stays isolated in
engine.py and is reached lazily through the service layer.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone

from .config import CalculationConfig, ephe_path_from_env
from .contract import BirthData
from .service import (
    calculate_chart, chart_to_json,
    ashtakavarga_charts as _service_ashtakavarga,
    gochara_transits as _service_gochara,
    shadbala as _service_shadbala,
    yogas as _service_yogas,
    full_report as _service_full_report,
)
from .bodies import MINIMAL_VERIFICATION_BODIES
from .envfile import load_dotenv
from . import dasha as _dasha
from . import vargas as _vargas
from . import aspects as _aspects
from . import dignities as _dignities
from . import ashtakavarga as _ashtakavarga
from . import report as _report
from . import report_contract as _report_contract
from . import vedic_math as _vm
from .errors import (
    SwissEphemerisUnavailableError,
    EphemerisDataMissingError,
    SilentFallbackDetectedError,
    AstrovaEphemerisError,
)

# A fixed, well-defined reference birth. NOT a source of expected values:
# expected values come from the engine and are cross-checked against
# independent references in the fixture flow (see fixtures/README.md).
REFERENCE_BIRTH = BirthData(
    year=1990, month=1, day=1, hour=12, minute=0, second=0,
    latitude=28.6139, longitude=77.2090,        # New Delhi
    iana_timezone="Asia/Kolkata",
    time_accuracy="exact",
    place_label="New Delhi, India",
)


# --------------------------------------------------------------------------- #
# verify
# --------------------------------------------------------------------------- #
def _fmt(lon: float) -> str:
    return f"{lon:10.6f}°"


def verify(argv=None) -> int:
    """Real Swiss Ephemeris verification. Exit codes:
    0 success | 2 swisseph missing | 3 data missing | 4 silent fallback |
    5 calc/invariant failure."""
    dotenv_path = load_dotenv()          # honor .env before reading config (no-op if absent)
    config = CalculationConfig.from_env()
    print("=" * 72)
    print("ASTROVA — Swiss Ephemeris verification")
    print("=" * 72)
    print(f".env loaded          : {dotenv_path or '(none found — using process env / defaults)'}")
    print(f"configured mode      : {config.ephemeris_mode}")
    print(f"ayanamsha            : {config.ayanamsha}")
    print(f"node type            : {config.node_type}")
    print(f"house system         : {config.house_system}")
    print(f"ASTROVA_EPHE_PATH    : {ephe_path_from_env() or '(unset)'}")
    print("-" * 72)

    try:
        chart = calculate_chart(REFERENCE_BIRTH, config=config)
    except SwissEphemerisUnavailableError as e:
        print("FAIL: Swiss Ephemeris (pyswisseph) is not available.\n")
        print(e)
        return 2
    except EphemerisDataMissingError as e:
        print("FAIL: Swiss Ephemeris data files are missing.\n")
        print(e)
        return 3
    except SilentFallbackDetectedError as e:
        print("FAIL: Swiss Ephemeris silently fell back to Moshier (data incomplete).\n")
        print(e)
        return 4
    except AstrovaEphemerisError as e:
        print("FAIL: calculation/invariant error.\n")
        print(f"{type(e).__name__}: {e}")
        return 5

    m = chart.meta
    print("Swiss Ephemeris ver. :", m.swiss_ephemeris_version)
    print("pyswisseph ver.      :", m.pyswisseph_version)
    print("ephemeris used       :", m.ephemeris_actually_used)
    print(f"local -> UTC         : {m.local_iso}  ->  {m.utc_iso}  "
          f"({m.tzname} {m.utc_offset_hours:+.2f}h)")
    print(f"Julian Day (swe)     : {m.julian_day_ut:.9f}")
    print(f"Julian Day (check)   : {m.julian_day_crosscheck:.9f}  "
          f"(Δ={abs(m.julian_day_ut - m.julian_day_crosscheck):.2e})")
    print(f"ayanamsha value      : {m.ayanamsha_value_deg:.6f}°")
    print("-" * 72)
    print(f"{'Body':<10}{'Sid. longitude':>16}  {'Rashi':<12}{'Nakshatra':<18}{'Pada':<5}{'Retro':<6}{'House'}")
    by_id = {p.body_id: p for p in chart.planets}
    for bid in MINIMAL_VERIFICATION_BODIES:
        p = by_id[bid]
        print(f"{p.display:<10}{_fmt(p.sidereal_longitude):>16}  "
              f"{p.sign.name:<12}{p.nakshatra.name:<18}{p.nakshatra.pada:<5}"
              f"{('yes' if p.retrograde else 'no'):<6}{p.house}")
    a = chart.ascendant
    print(f"{'Ascendant':<10}{_fmt(a.sidereal_longitude):>16}  "
          f"{a.sign.name:<12}{a.nakshatra.name:<18}{a.nakshatra.pada}")
    print("-" * 72)
    print("Houses (sidereal cusps):")
    for h in chart.houses:
        print(f"  H{h.house:<2} {h.sidereal_longitude:10.6f}°  (sign #{h.sign_number})")
    print("-" * 72)

    # A green result requires a real calc in the configured mode (invariants
    # already enforced no silent fallback + JD cross-check inside build_chart).
    if config.ephemeris_mode == "swieph" and m.ephemeris_actually_used != "swieph":
        print(f"FAIL: expected swieph, engine used {m.ephemeris_actually_used}.")
        return 4

    print("RESULT: ENGINE VERIFIED — real Swiss Ephemeris calculation succeeded,")
    print("        all invariants passed, no silent precision fallback.")
    if config.ephemeris_mode == "moshier":
        print("NOTE: Moshier mode is a lower-precision smoke test. Provision .se1")
        print("      files and re-run in swieph mode before trusting production values.")
    return 0


# --------------------------------------------------------------------------- #
# inspect
# --------------------------------------------------------------------------- #
def _parse_inspect_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="astrova-inspect", description="Astrova chart inspector (debug mode)")
    p.add_argument("--date", required=True, help="birth date YYYY-MM-DD")
    p.add_argument("--time", required=True, help="birth time HH:MM or HH:MM:SS (local)")
    p.add_argument("--lat", required=True, type=float, help="latitude (+N/-S)")
    p.add_argument("--lon", required=True, type=float, help="longitude (+E/-W)")
    p.add_argument("--tz", required=True, help="IANA timezone, e.g. Asia/Kolkata")
    p.add_argument("--place", default=None, help="human-readable place label")
    p.add_argument("--accuracy", default="exact", choices=("exact", "approximate", "unknown"))
    p.add_argument("--fold", default=0, type=int, choices=(0, 1),
                   help="DST ambiguity selector (0=first/DST, 1=second/standard)")
    p.add_argument("--json", action="store_true", help="also print full StructuredChart JSON")
    return p.parse_args(argv)


def _build_birth(a: argparse.Namespace) -> BirthData:
    y, mo, d = (int(x) for x in a.date.split("-"))
    parts = [int(x) for x in a.time.split(":")]
    hh = parts[0]
    mm = parts[1] if len(parts) > 1 else 0
    ss = parts[2] if len(parts) > 2 else 0
    return BirthData(y, mo, d, hh, mm, ss, latitude=a.lat, longitude=a.lon,
                     iana_timezone=a.tz, time_accuracy=a.accuracy,
                     place_label=a.place, fold=a.fold)


def inspect(argv=None) -> int:
    """Dump the full deterministic pipeline for arbitrary birth data. Exit 1 on
    any hard-fail (missing dependency/data or invariant violation)."""
    a = _parse_inspect_args(argv)
    load_dotenv()                        # honor .env before reading config (no-op if absent)
    config = CalculationConfig.from_env()
    try:
        birth = _build_birth(a)
        chart = calculate_chart(birth, config=config)
    except AstrovaEphemerisError as e:
        print(f"HARD-FAIL ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    m = chart.meta
    print("┌─ INPUT ─────────────────────────────────────────────────────────────")
    print(f"│ {a.place or '(no label)'}  lat={a.lat}  lon={a.lon}")
    print(f"│ local {m.local_iso}  [{birth.time_accuracy}]  tz={m.iana_timezone}")
    print("├─ TIME RESOLUTION ───────────────────────────────────────────────────")
    print(f"│ tzname={m.tzname}  offset={m.utc_offset_hours:+.2f}h  "
          f"ambiguous={m.dst_ambiguous}  nonexistent={m.dst_nonexistent}")
    print(f"│ UTC   {m.utc_iso}")
    print(f"│ JD    {m.julian_day_ut:.9f} (swe)  |  {m.julian_day_crosscheck:.9f} (check)")
    print("├─ CONFIG / ENGINE ───────────────────────────────────────────────────")
    print(f"│ mode={m.ephemeris_actually_used}  ayanamsha={m.ayanamsha_name} "
          f"({m.ayanamsha_value_deg:.6f}°)  houses={config.house_system}")
    print(f"│ swe={m.swiss_ephemeris_version}  pyswisseph={m.pyswisseph_version}  "
          f"flags={m.swe_flags}  ephe_path={ephe_path_from_env() or '(unset)'}")
    print("├─ LAGNA / ANGLES ────────────────────────────────────────────────────")
    asc = chart.ascendant
    print(f"│ Lagna {asc.sidereal_longitude:.6f}°  {asc.sign.name} "
          f"({asc.sign.sanskrit})  {asc.nakshatra.name} pada {asc.nakshatra.pada}")
    print(f"│ MC    {chart.midheaven.sidereal_longitude:.6f}°  {chart.midheaven.sign.name}")
    print("├─ PLANETS ───────────────────────────────────────────────────────────")
    for p in chart.planets:
        print(f"│ {p.display:<9}{p.sidereal_longitude:10.6f}°  H{p.house:<2} "
              f"{p.sign.name:<12}{p.nakshatra.name} pada {p.nakshatra.pada}"
              f"{'  (R)' if p.retrograde else ''}")
    print("├─ HOUSES ────────────────────────────────────────────────────────────")
    for h in chart.houses:
        print(f"│ H{h.house:<2} {h.sidereal_longitude:10.6f}°  sign#{h.sign_number}")
    print("└─────────────────────────────────────────────────────────────────────")

    if a.json:
        print(chart_to_json(chart))
    return 0


# --------------------------------------------------------------------------- #
# dasha
# --------------------------------------------------------------------------- #
def _parse_dasha_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="astrova-dasha",
        description="Astrova Vimshottari dasha timeline for a birth (debug mode)")
    p.add_argument("--date", required=True, help="birth date YYYY-MM-DD")
    p.add_argument("--time", required=True, help="birth time HH:MM or HH:MM:SS (local)")
    p.add_argument("--lat", required=True, type=float, help="latitude (+N/-S)")
    p.add_argument("--lon", required=True, type=float, help="longitude (+E/-W)")
    p.add_argument("--tz", required=True, help="IANA timezone, e.g. Asia/Kolkata")
    p.add_argument("--place", default=None, help="human-readable place label")
    p.add_argument("--accuracy", default="exact", choices=("exact", "approximate", "unknown"))
    p.add_argument("--fold", default=0, type=int, choices=(0, 1),
                   help="DST ambiguity selector (0=first/DST, 1=second/standard)")
    p.add_argument("--levels", default=3, type=int, choices=(1, 2, 3),
                   help="1=Maha, 2=+Antar, 3=+Pratyantar (default 3)")
    p.add_argument("--at", default=None,
                   help="instant to report the active period for, YYYY-MM-DD "
                        "(default: today, UTC)")
    p.add_argument("--json", action="store_true",
                   help="print the timeline as JSON instead of a table")
    return p.parse_args(argv)


def dasha(argv=None) -> int:
    """Print the Vimshottari dasha timeline (Maha/Antar/Pratyantar) for a birth.

    HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable —
    the Moon's longitude must come from a real calculation, never a guess."""
    a = _parse_dasha_args(argv)
    load_dotenv()                        # honor .env before reading config (no-op if absent)
    config = CalculationConfig.from_env()
    try:
        birth = _build_birth(a)
        chart = calculate_chart(birth, config=config, dasha_levels=a.levels)
    except AstrovaEphemerisError as e:
        print(f"HARD-FAIL ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    if not chart.dashas:
        print("HARD-FAIL: no dasha timeline produced (Moon missing).", file=sys.stderr)
        return 1

    # rebuild typed periods for querying the active chain (the chart stores the
    # serialized form; the engine module is the source of truth for the math)
    m = chart.meta
    moon_lon = chart.dashas["moon_longitude"]
    birth_utc = datetime.fromisoformat(m.utc_iso)
    periods = _dasha.build_vimshottari(birth_utc, moon_lon, levels=a.levels)

    lord, elapsed, balance = _dasha.starting_dasha(moon_lon)
    print("=" * 72)
    print("ASTROVA — Vimshottari dasha timeline")
    print("=" * 72)
    print(f"{a.place or '(no label)'}   local {m.local_iso}  ->  UTC {m.utc_iso}")
    print(f"Moon (sidereal)      : {moon_lon:.6f}°   nakshatra lord = {lord.upper()}")
    print(f"Starting Mahadasha   : {lord.upper()}  "
          f"(balance {balance:.4f} yr ≈ {balance * _dasha.DASHA_YEAR_DAYS:.1f} days at birth)")
    print(f"Conventions          : 120-yr cycle · year = {_dasha.DASHA_YEAR_DAYS} days · "
          f"balance from Moon nakshatra fraction")
    print("-" * 72)

    if a.json:
        print(chart_to_json(chart))
        return 0

    def _day(iso: str) -> str:
        return iso[:10]

    for p in periods:
        print(f"■ {p.lord.upper():<8} {_day(p.start_iso)} → {_day(p.end_iso)}  "
              f"({p.duration_years:5.2f} yr)")
        if a.levels >= 2:
            for ant in p.sub_periods:
                print(f"    {ant.lord:<8} {_day(ant.start_iso)} → {_day(ant.end_iso)}"
                      f"   ({ant.duration_years * 12:5.2f} mo)")

    # active period at --at (or today)
    if a.at:
        y, mo, d = (int(x) for x in a.at.split("-"))
        when = datetime(y, mo, d, tzinfo=timezone.utc)
    else:
        when = datetime.now(timezone.utc)
    active = _dasha.find_active(periods, when)
    print("-" * 72)
    print(f"ACTIVE on {when.date()} (UTC):")
    if active.maha:
        print(f"  Mahadasha       : {active.maha.lord.upper():<8} ends {_day(active.maha.end_iso)}"
              f"  ({active.remaining_days_maha / _dasha.DASHA_YEAR_DAYS:.2f} yr left)")
    if active.antar:
        print(f"  Antardasha      : {active.antar.lord.upper():<8} ends {_day(active.antar.end_iso)}"
              f"  ({active.remaining_days_antar:.0f} days left)")
    if active.pratyantar:
        print(f"  Pratyantardasha : {active.pratyantar.lord.upper():<8} ends {_day(active.pratyantar.end_iso)}"
              f"  ({active.remaining_days_pratyantar:.0f} days left)")
    if not active.maha:
        print("  (outside the computed range — extend with more mahadashas)")
    print("=" * 72)
    return 0


# --------------------------------------------------------------------------- #
# varga
# --------------------------------------------------------------------------- #
def _parse_varga_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="astrova-varga",
        description="Astrova divisional-chart (Shodasavarga) placements (debug mode)")
    p.add_argument("--date", required=True, help="birth date YYYY-MM-DD")
    p.add_argument("--time", required=True, help="birth time HH:MM or HH:MM:SS (local)")
    p.add_argument("--lat", required=True, type=float, help="latitude (+N/-S)")
    p.add_argument("--lon", required=True, type=float, help="longitude (+E/-W)")
    p.add_argument("--tz", required=True, help="IANA timezone, e.g. Asia/Kolkata")
    p.add_argument("--place", default=None, help="human-readable place label")
    p.add_argument("--accuracy", default="exact", choices=("exact", "approximate", "unknown"))
    p.add_argument("--fold", default=0, type=int, choices=(0, 1),
                   help="DST ambiguity selector (0=first/DST, 1=second/standard)")
    p.add_argument("--varga", default="D9", type=lambda s: s.upper(),
                   choices=_vargas.SHODASAVARGA,
                   help="which divisional chart to show (default D9 Navamsa)")
    p.add_argument("--all", action="store_true",
                   help="show all sixteen Shodasavarga signs for every body")
    p.add_argument("--json", action="store_true",
                   help="emit the placements as JSON instead of a table")
    return p.parse_args(argv)


def _chart_positions(chart) -> "list[tuple[str, float]]":
    """Ordered (label, sidereal_longitude) for the Lagna + every planet.

    Longitudes come straight from the real StructuredChart — this never invents
    or recomputes a position; the varga layer is pure sign arithmetic on them."""
    rows = [("Lagna", chart.ascendant.sidereal_longitude)]
    rows.extend((p.display, p.sidereal_longitude) for p in chart.planets)
    return rows


def varga(argv=None) -> int:
    """Print divisional-chart sign placements (Shodasavarga) for a birth.

    HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable —
    every varga sign is derived from a REAL longitude, never a guess.

    Reminder: varga *sign* rules are documented Parashari algorithms that still
    require stage-1 independent cross-check against trusted Jyotish software
    before production trust (see vargas.conventions()['verification'])."""
    a = _parse_varga_args(argv)
    load_dotenv()                        # honor .env before reading config (no-op if absent)
    config = CalculationConfig.from_env()
    try:
        birth = _build_birth(a)
        # dasha_levels=0 → skip the dasha timeline; we only need positions here.
        chart = calculate_chart(birth, config=config, dasha_levels=0)
    except AstrovaEphemerisError as e:
        print(f"HARD-FAIL ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    m = chart.meta
    positions = _chart_positions(chart)

    if a.json:
        import json
        payload = {
            "conventions": _vargas.conventions(),
            "meta": {"local": m.local_iso, "utc": m.utc_iso,
                     "ayanamsha": m.ayanamsha_name},
            "positions": {label: lon for label, lon in positions},
        }
        if a.all:
            payload["vargas"] = {
                label: _vargas.all_divisional_signs(lon) for label, lon in positions
            }
        else:
            payload["varga"] = a.varga
            payload["placements"] = {
                label: _vargas.sign_info(_vargas.divisional_sign_index(lon, a.varga))
                for label, lon in positions
            }
        print(json.dumps(payload, indent=2))
        return 0

    print("=" * 78)
    print("ASTROVA — divisional charts (Shodasavarga)")
    print("=" * 78)
    print(f"{a.place or '(no label)'}   local {m.local_iso}  ->  UTC {m.utc_iso}")
    print(f"ayanamsha            : {m.ayanamsha_name} ({m.ayanamsha_value_deg:.6f}°)")
    print("NOTE: varga SIGN rules await stage-1 cross-check before production trust.")
    print("-" * 78)

    if a.all:
        keys = _vargas.SHODASAVARGA
        header = f"{'Body':<10}" + "".join(f"{k:>4}" for k in keys)
        print(header)
        print("-" * len(header))
        for label, lon in positions:
            cells = "".join(
                f"{_vargas.divisional_sign_index(lon, k) + 1:>4}" for k in keys
            )
            print(f"{label:<10}{cells}")
        print("-" * 78)
        print("cells = sign number 1..12 (1=Aries … 12=Pisces); D1 is the Rashi.")
    else:
        scheme = _vargas.VARGA_SCHEMES[a.varga]
        print(f"Varga {scheme.key} — {scheme.name} ({scheme.divisions} parts): {scheme.signifies}")
        print("-" * 78)
        print(f"{'Body':<10}{'sid. longitude':>16}   {'Rashi (D1)':<16}{scheme.key + ' sign':<16}")
        for label, lon in positions:
            d1 = _vargas.sign_info(_vargas.divisional_sign_index(lon, "D1"))
            dn = _vargas.sign_info(_vargas.divisional_sign_index(lon, a.varga))
            print(f"{label:<10}{_fmt(lon):>16}   "
                  f"{d1['name']:<16}{dn['name']:<16}")
    print("=" * 78)
    return 0


# --------------------------------------------------------------------------- #
# aspects (graha drishti)
# --------------------------------------------------------------------------- #
def _parse_aspects_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="astrova-aspects",
        description="Astrova graha drishti (planetary aspects) for a birth (debug mode)")
    p.add_argument("--date", required=True, help="birth date YYYY-MM-DD")
    p.add_argument("--time", required=True, help="birth time HH:MM or HH:MM:SS (local)")
    p.add_argument("--lat", required=True, type=float, help="latitude (+N/-S)")
    p.add_argument("--lon", required=True, type=float, help="longitude (+E/-W)")
    p.add_argument("--tz", required=True, help="IANA timezone, e.g. Asia/Kolkata")
    p.add_argument("--place", default=None, help="human-readable place label")
    p.add_argument("--accuracy", default="exact", choices=("exact", "approximate", "unknown"))
    p.add_argument("--fold", default=0, type=int, choices=(0, 1),
                   help="DST ambiguity selector (0=first/DST, 1=second/standard)")
    p.add_argument("--nodes", default=_aspects.DEFAULT_NODE_ASPECTS,
                   choices=sorted(_aspects.NODE_ASPECT_EXTRA),
                   help="disputed Rahu/Ketu aspect convention (default seventh_only)")
    p.add_argument("--json", action="store_true",
                   help="emit the aspects as JSON instead of a table")
    return p.parse_args(argv)


_SIGN_ABBR = ("Ari", "Tau", "Gem", "Can", "Leo", "Vir",
              "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis")


def _ordinal(n: int) -> str:
    if 10 <= n % 100 <= 20:
        suf = "th"
    else:
        suf = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def _chart_sign_by_body(chart) -> "list[tuple[str, str, int]]":
    """Ordered (body_id, display, 0-based sign index) for the Lagna + planets.

    Sign indices come from the REAL StructuredChart longitudes — this never
    invents a position; graha drishti is pure whole-sign arithmetic on them."""
    rows = [("ascendant", "Lagna", _vm.sign_index(chart.ascendant.sidereal_longitude))]
    rows.extend(
        (p.body_id, p.display, _vm.sign_index(p.sidereal_longitude)) for p in chart.planets
    )
    return rows


def aspects(argv=None) -> int:
    """Print graha drishti (planetary aspects) for a birth.

    HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable —
    every sign position is derived from a REAL longitude, never a guess.

    Reminder: the Mars/Jupiter/Saturn special aspects and the universal 7th are
    undisputed classical Parashari rules, but the Rahu/Ketu convention is
    disputed and flagged for expert review (see aspects.conventions())."""
    a = _parse_aspects_args(argv)
    load_dotenv()                        # honor .env before reading config (no-op if absent)
    config = CalculationConfig.from_env()
    try:
        birth = _build_birth(a)
        # dasha_levels=0 → skip the dasha timeline; we only need positions here.
        chart = calculate_chart(birth, config=config, dasha_levels=0)
    except AstrovaEphemerisError as e:
        print(f"HARD-FAIL ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    m = chart.meta
    rows = _chart_sign_by_body(chart)
    sign_by_body = {bid: s for bid, _disp, s in rows}
    disp = {bid: d for bid, d, _s in rows}
    occupants: "dict[int, list[str]]" = {}
    for bid, d, s in rows:
        occupants.setdefault(s, []).append(d)

    edges = _aspects.aspects_between(sign_by_body, node_aspects=a.nodes)

    if a.json:
        import json
        payload = {
            "conventions": _aspects.conventions(node_aspects=a.nodes),
            "meta": {"local": m.local_iso, "utc": m.utc_iso, "ayanamsha": m.ayanamsha_name},
            "positions": {disp[bid]: _SIGN_ABBR[s] for bid, s in sign_by_body.items()},
            "aspects": edges,
        }
        print(json.dumps(payload, indent=2))
        return 0

    print("=" * 78)
    print("ASTROVA — planetary aspects (graha drishti)")
    print("=" * 78)
    print(f"{a.place or '(no label)'}   local {m.local_iso}  ->  UTC {m.utc_iso}")
    print(f"ayanamsha            : {m.ayanamsha_name} ({m.ayanamsha_value_deg:.6f}°)")
    print(f"node convention      : {a.nodes}  (Rahu/Ketu aspects are disputed — expert review)")
    print("NOTE: Mars 4/8, Jupiter 5/9, Saturn 3/10 + the universal 7th are classical;")
    print("      nodal aspects await expert review. Whole-sign drishti only.")
    print("-" * 78)
    print(f"{'Body':<10}{'Sign':<6} Aspects  (Nth -> sign : bodies there)")
    print("-" * 78)
    for bid, d, s in rows:
        offs = sorted(_aspects.aspect_offsets(bid, node_aspects=a.nodes))
        if not offs:
            print(f"{d:<10}{_SIGN_ABBR[s]:<6} (casts no graha drishti)")
            continue
        parts = []
        for off in offs:
            t = (s + off) % 12
            there = [x for x in occupants.get(t, []) if x != d]
            tag = f" ({', '.join(there)})" if there else ""
            parts.append(f"{_ordinal(off + 1)}->{_SIGN_ABBR[t]}{tag}")
        print(f"{d:<10}{_SIGN_ABBR[s]:<6} " + "  ".join(parts))

    print("-" * 78)
    print("Body-to-body aspects:")
    mutual = {frozenset(p) for p in _aspects.mutual_aspects(sign_by_body, node_aspects=a.nodes)}
    if not edges:
        print("  (none)")
    for r in edges:
        tag = "  [mutual]" if frozenset((r["from"], r["to"])) in mutual else ""
        print(f"  {disp[r['from']]:<9} --{_ordinal(r['nth']):>4}-->  {disp[r['to']]:<9}{tag}")
    print("=" * 78)
    return 0


# --------------------------------------------------------------------------- #
# dignities (classical dignities & relationships)
# --------------------------------------------------------------------------- #
def _parse_dignities_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="astrova-dignities",
        description="Astrova planetary dignities & relationships for a birth (debug mode)")
    p.add_argument("--date", required=True, help="birth date YYYY-MM-DD")
    p.add_argument("--time", required=True, help="birth time HH:MM or HH:MM:SS (local)")
    p.add_argument("--lat", required=True, type=float, help="latitude (+N/-S)")
    p.add_argument("--lon", required=True, type=float, help="longitude (+E/-W)")
    p.add_argument("--tz", required=True, help="IANA timezone, e.g. Asia/Kolkata")
    p.add_argument("--place", default=None, help="human-readable place label")
    p.add_argument("--accuracy", default="exact", choices=("exact", "approximate", "unknown"))
    p.add_argument("--fold", default=0, type=int, choices=(0, 1),
                   help="DST ambiguity selector (0=first/DST, 1=second/standard)")
    p.add_argument("--json", action="store_true",
                   help="emit dignities/relationships as JSON instead of a table")
    return p.parse_args(argv)


_GRAHA_ABBR = {"sun": "Sun", "moon": "Moon", "mars": "Mars", "mercury": "Merc",
               "jupiter": "Jup", "venus": "Ven", "saturn": "Sat"}
_COMPOUND_CODE = {"great_friend": "GF", "friend": "F ", "neutral": "N ",
                  "enemy": "E ", "great_enemy": "GE"}


def dignities(argv=None) -> int:
    """Print classical dignities & relationships for a birth's classical grahas.

    HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable —
    every sign position is derived from a REAL longitude, never a guess.

    Restricted to the seven classical grahas (Sun..Saturn); Rahu/Ketu dignities
    are disputed and deliberately EXCLUDED (never fabricated). Exaltation/
    debilitation/own/moolatrikona SIGNS are undisputed classical rules, but the
    moolatrikona degree boundaries and any nodal handling are flagged for expert
    review (see dignities.conventions())."""
    a = _parse_dignities_args(argv)
    load_dotenv()                        # honor .env before reading config (no-op if absent)
    config = CalculationConfig.from_env()
    try:
        birth = _build_birth(a)
        # dasha_levels=0 → skip the dasha timeline; we only need positions here.
        chart = calculate_chart(birth, config=config, dasha_levels=0)
    except AstrovaEphemerisError as e:
        print(f"HARD-FAIL ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    m = chart.meta
    present = [
        (p.body_id, p.display, p.sidereal_longitude)
        for p in chart.planets if p.body_id in _dignities.CLASSICAL_GRAHAS
    ]
    order = {g: i for i, g in enumerate(_dignities.CLASSICAL_GRAHAS)}
    present.sort(key=lambda r: order[r[0]])
    dig = {bid: _dignities.dignity_at(bid, lon) for bid, _d, lon in present}
    sign_by_body = {bid: _vm.sign_index(lon) for bid, _d, lon in present}
    excluded = sorted({p.body_id for p in chart.planets if p.body_id in _dignities.NODES})

    if a.json:
        import json
        ids = [bid for bid, _d, _l in present]
        compound = [
            _dignities.compound_relation(x, y, sign_by_body[x], sign_by_body[y])
            for x in ids for y in ids if x != y
        ]
        payload = {
            "conventions": _dignities.conventions(),
            "meta": {"local": m.local_iso, "utc": m.utc_iso, "ayanamsha": m.ayanamsha_name},
            "dignities": {bid: dig[bid] for bid, _d, _l in present},
            "compound_relationships": compound,
            "excluded": excluded,
        }
        print(json.dumps(payload, indent=2))
        return 0

    print("=" * 78)
    print("ASTROVA — planetary dignities & relationships")
    print("=" * 78)
    print(f"{a.place or '(no label)'}   local {m.local_iso}  ->  UTC {m.utc_iso}")
    print(f"ayanamsha            : {m.ayanamsha_name} ({m.ayanamsha_value_deg:.6f}°)")
    print("scope                : seven classical grahas; Rahu/Ketu excluded (disputed)")
    print("NOTE: exalt/debil/own/moolatrikona SIGNS are classical; MT degree boundaries")
    print("      and any nodal handling await expert review. Interpretation out of scope.")
    print("-" * 78)
    print(f"{'Body':<8}{'Sign':<6}{'Deg':>7}   {'Dignity':<15}{'sign lord'}")
    print("-" * 78)
    for bid, d, _lon in present:
        r = dig[bid]
        print(f"{d:<8}{_SIGN_ABBR[r['sign'] - 1]:<6}{r['degree_in_sign']:>7.2f}   "
              f"{r['dignity']:<15}{r['sign_lord']}")
    if excluded:
        print(f"{'(excluded, disputed)':<21}{', '.join(excluded)}")

    # Compound (panchadha maitri) matrix — how the ROW planet sees the COLUMN planet.
    print("-" * 78)
    print("Compound relationship (panchadha maitri) — ROW planet's view OF COLUMN planet:")
    ids = [bid for bid, _d, _l in present]
    head = "        " + "".join(f"{_GRAHA_ABBR[c]:>6}" for c in ids)
    print(head)
    for x in ids:
        cells = []
        for y in ids:
            if x == y:
                cells.append(f"{'·':>6}")
            else:
                rel = _dignities.compound_relation(x, y, sign_by_body[x], sign_by_body[y])["relation"]
                cells.append(f"{_COMPOUND_CODE[rel].strip():>6}")
        print(f"{_GRAHA_ABBR[x]:<8}" + "".join(cells))
    print("-" * 78)
    print("legend: GF great-friend · F friend · N neutral · E enemy · GE great-enemy")
    print("        (natural[+1/0/-1] + temporal[+1/-1]; relationships are DIRECTED)")
    print("=" * 78)
    return 0


# --------------------------------------------------------------------------- #
# ashtakavarga (bindu / benefic-point tables)
# --------------------------------------------------------------------------- #
def _parse_ashtakavarga_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="astrova-ashtakavarga",
        description="Astrova Ashtakavarga (bindu / benefic-point) tables for a birth (debug mode)")
    p.add_argument("--date", required=True, help="birth date YYYY-MM-DD")
    p.add_argument("--time", required=True, help="birth time HH:MM or HH:MM:SS (local)")
    p.add_argument("--lat", required=True, type=float, help="latitude (+N/-S)")
    p.add_argument("--lon", required=True, type=float, help="longitude (+E/-W)")
    p.add_argument("--tz", required=True, help="IANA timezone, e.g. Asia/Kolkata")
    p.add_argument("--place", default=None, help="human-readable place label")
    p.add_argument("--accuracy", default="exact", choices=("exact", "approximate", "unknown"))
    p.add_argument("--fold", default=0, type=int, choices=(0, 1),
                   help="DST ambiguity selector (0=first/DST, 1=second/standard)")
    p.add_argument("--json", action="store_true",
                   help="emit the bindu tables as JSON instead of a grid")
    return p.parse_args(argv)


def ashtakavarga(argv=None) -> int:
    """Print the Ashtakavarga bindu tables (BAV per planet + SAV) for a birth.

    HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable —
    every contributor's sign is derived from a REAL longitude, never a guess.
    Ashtakavarga also needs all seven classical grahas + the Lagna; if any is
    somehow absent the service refuses to fabricate one and this reports the
    hard-fail rather than inventing a position.

    Reminder: the per-planet column totals (48/49/39/54/56/52/39 = 337) are a
    universally cited invariant, but the individual benefic-place cells await
    stage-1 independent cross-check before production trust
    (see ashtakavarga.conventions()['verification'])."""
    a = _parse_ashtakavarga_args(argv)
    load_dotenv()                        # honor .env before reading config (no-op if absent)
    config = CalculationConfig.from_env()
    try:
        birth = _build_birth(a)
        # dasha_levels=0 → skip the dasha timeline; we only need positions here.
        chart = calculate_chart(birth, config=config, dasha_levels=0)
    except AstrovaEphemerisError as e:
        print(f"HARD-FAIL ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    try:
        result = _service_ashtakavarga(chart)
    except ValueError as e:                # incomplete chart — never fabricate
        print(f"HARD-FAIL (incomplete chart): {e}", file=sys.stderr)
        return 1

    m = chart.meta
    positions = result["positions"]        # {contributor: sign_number 1..12}
    bhinna = result["bhinna"]              # {graha: {"bindus": [...], "total": int}}
    sarva = result["sarva"]                # {"bindus": [...], "total": 337}

    if a.json:
        import json
        payload = {
            "conventions": result["conventions"],
            "meta": {"local": m.local_iso, "utc": m.utc_iso, "ayanamsha": m.ayanamsha_name},
            "positions": positions,
            "bhinna": bhinna,
            "sarva": sarva,
        }
        print(json.dumps(payload, indent=2))
        return 0

    print("=" * 78)
    print("ASTROVA — Ashtakavarga (bindu tables)")
    print("=" * 78)
    print(f"{a.place or '(no label)'}   local {m.local_iso}  ->  UTC {m.utc_iso}")
    print(f"ayanamsha            : {m.ayanamsha_name} ({m.ayanamsha_value_deg:.6f}°)")
    print("scope                : seven classical grahas + Lagna; core BAV/SAV only")
    print("NOTE: per-planet totals (48/49/39/54/56/52/39 = 337) are a classical invariant,")
    print("      but the benefic-place cells await stage-1 cross-check. Shodhana/Kakshya")
    print("      reductions are out of scope. Columns below are RASHIS (Aries..Pisces).")
    print("-" * 78)

    # contributor positions
    pos_str = "  ".join(f"{_GRAHA_ABBR.get(c, 'Lagna')}={_SIGN_ABBR[positions[c] - 1]}"
                        for c in _ashtakavarga.CONTRIBUTORS)
    print(f"positions : {pos_str}")
    print("-" * 78)

    # grid: rows = planets (BAV), columns = the twelve rashis, last column = total
    header = f"{'Planet':<8}" + "".join(f"{s:>4}" for s in _SIGN_ABBR) + f"{'Tot':>6}"
    print(header)
    print("-" * len(header))
    for g in _ashtakavarga.CLASSICAL_GRAHAS:
        cells = "".join(f"{v:>4}" for v in bhinna[g]["bindus"])
        print(f"{_GRAHA_ABBR[g]:<8}{cells}{bhinna[g]['total']:>6}")
    print("-" * len(header))
    sav_cells = "".join(f"{v:>4}" for v in sarva["bindus"])
    print(f"{'SAV':<8}{sav_cells}{sarva['total']:>6}")
    print("=" * 78)
    return 0


# --------------------------------------------------------------------------- #
# gochara (transits)
# --------------------------------------------------------------------------- #
def _parse_gochara_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="astrova-gochara",
        description="Astrova Gochara (transits) relative to a natal chart (debug mode)")
    # natal chart (the reference)
    p.add_argument("--date", required=True, help="NATAL birth date YYYY-MM-DD")
    p.add_argument("--time", required=True, help="NATAL birth time HH:MM or HH:MM:SS (local)")
    p.add_argument("--lat", required=True, type=float, help="NATAL latitude (+N/-S)")
    p.add_argument("--lon", required=True, type=float, help="NATAL longitude (+E/-W)")
    p.add_argument("--tz", required=True, help="NATAL IANA timezone, e.g. Asia/Kolkata")
    p.add_argument("--place", default=None, help="natal place label")
    p.add_argument("--accuracy", default="exact", choices=("exact", "approximate", "unknown"))
    p.add_argument("--fold", default=0, type=int, choices=(0, 1),
                   help="natal DST ambiguity selector (0=first/DST, 1=second/standard)")
    # transit moment (defaults to NOW at the natal location/timezone)
    p.add_argument("--transit-date", default=None,
                   help="transit date YYYY-MM-DD (default: today in the transit tz)")
    p.add_argument("--transit-time", default=None,
                   help="transit time HH:MM[:SS] (default: now in the transit tz)")
    p.add_argument("--transit-tz", default=None,
                   help="transit IANA timezone (default: the natal tz)")
    p.add_argument("--transit-lat", default=None, type=float,
                   help="transit latitude (default: natal lat; only affects the transit Lagna, unused for Moon reference)")
    p.add_argument("--transit-lon", default=None, type=float,
                   help="transit longitude (default: natal lon)")
    # verdict options
    p.add_argument("--reference", default="moon", choices=("moon", "ascendant"),
                   help="count transits from the natal Moon (default) or Lagna")
    p.add_argument("--no-vedha", action="store_true",
                   help="skip the (disputed) Vedha obstruction analysis")
    p.add_argument("--no-ashtakavarga", action="store_true",
                   help="skip the Ashtakavarga transit-strength column")
    p.add_argument("--json", action="store_true",
                   help="emit the transit report as JSON instead of a table")
    return p.parse_args(argv)


def _resolve_transit_birth(a: argparse.Namespace) -> BirthData:
    """Build the transit-moment BirthData, defaulting to *now* at the natal
    location/timezone. Uses only real wall-clock values — the transiting
    positions themselves still come from a real Swiss Ephemeris calc."""
    from zoneinfo import ZoneInfo

    tz = a.transit_tz or a.tz
    lat = a.transit_lat if a.transit_lat is not None else a.lat
    lon = a.transit_lon if a.transit_lon is not None else a.lon
    now_local = datetime.now(ZoneInfo(tz))
    date_str = a.transit_date or now_local.strftime("%Y-%m-%d")
    time_str = a.transit_time or now_local.strftime("%H:%M:%S")

    y, mo, d = (int(x) for x in date_str.split("-"))
    parts = [int(x) for x in time_str.split(":")]
    hh = parts[0]
    mm = parts[1] if len(parts) > 1 else 0
    ss = parts[2] if len(parts) > 2 else 0
    return BirthData(y, mo, d, hh, mm, ss, latitude=lat, longitude=lon,
                     iana_timezone=tz, time_accuracy="exact",
                     place_label="transit moment")


_NODE_ABBR = {"rahu": "Rahu", "ketu": "Ketu"}


def gochara(argv=None) -> int:
    """Print the Gochara (transit) report for a natal chart against a transit moment.

    HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable —
    BOTH the natal reference and the transit positions come from REAL
    calculations, never a guess. With Ashtakavarga enabled the natal chart must
    contain all seven classical grahas + the Lagna; if any is absent the service
    refuses to fabricate one and this reports the hard-fail.

    Reminder: the transit-house count is undisputed, but the favorable-house and
    (especially) Vedha tables are standard classical tables awaiting stage-1
    independent cross-check before production trust; Rahu/Ketu get a transit
    house but no verdict (disputed) — see gochara.conventions()."""
    a = _parse_gochara_args(argv)
    load_dotenv()                        # honor .env before reading config (no-op if absent)
    config = CalculationConfig.from_env()
    try:
        natal_birth = _build_birth(a)
        transit_birth = _resolve_transit_birth(a)
        # dasha_levels=0 → skip the dasha timeline; we only need positions here.
        natal = calculate_chart(natal_birth, config=config, dasha_levels=0)
        transit = calculate_chart(transit_birth, config=config, dasha_levels=0)
    except AstrovaEphemerisError as e:
        print(f"HARD-FAIL ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    try:
        result = _service_gochara(
            natal, transit,
            reference=a.reference,
            use_vedha=not a.no_vedha,
            use_ashtakavarga=not a.no_ashtakavarga,
        )
    except ValueError as e:                # incomplete natal chart — never fabricate
        print(f"HARD-FAIL (incomplete natal chart): {e}", file=sys.stderr)
        return 1

    nm, tm = natal.meta, transit.meta
    ref = result["reference"]
    ref_label = "Moon (Chandra Lagna)" if ref["kind"] == "moon" else "Lagna (Ascendant)"

    if a.json:
        import json
        payload = {
            "conventions": result["conventions"],
            "natal": {"local": nm.local_iso, "utc": nm.utc_iso, "ayanamsha": nm.ayanamsha_name},
            "transit": {"local": tm.local_iso, "utc": tm.utc_iso},
            "reference": result["reference"],
            "transits": result["transits"],
            "nodes": result["nodes"],
        }
        print(json.dumps(payload, indent=2))
        return 0

    print("=" * 78)
    print("ASTROVA — Gochara (transits)")
    print("=" * 78)
    print(f"natal    : {a.place or '(no label)'}   local {nm.local_iso}  ->  UTC {nm.utc_iso}")
    print(f"transit  : local {tm.local_iso}  ->  UTC {tm.utc_iso}")
    print(f"ayanamsha: {nm.ayanamsha_name} ({nm.ayanamsha_value_deg:.6f}°)")
    print(f"reference: {ref_label} at {_SIGN_ABBR[ref['sign'] - 1]}"
          f"   (transits counted whole-sign, inclusive)")
    print("NOTE: the transit-house count is undisputed; the favorable-house and Vedha")
    print("      tables await stage-1 cross-check. Rahu/Ketu get a house but no verdict.")
    print("-" * 78)
    header = (f"{'Planet':<8}{'Sign':<6}{'House':>6}  {'Verdict':<12}"
              f"{'Ashtakavarga':<16}{'Vedha'}")
    print(header)
    print("-" * 78)
    for t in result["transits"]:
        pl = _GRAHA_ABBR.get(t["planet"], t["planet"].title())
        sign = _SIGN_ABBR[t["transit_sign"] - 1]
        house = _ordinal(t["house_from_reference"])
        verdict = "favorable" if t["favorable"] else "unfavorable"
        av = t["ashtakavarga"]
        av_str = f"{av['bindus']} bindus {av['classification']}" if av else "—"
        v = t["vedha"]
        if v is None:
            vedha_str = "—"
        elif v["vedha_house"] is None:
            vedha_str = "(no vedha house)"
        elif v["obstructed"]:
            vedha_str = "OBSTRUCTED by " + ", ".join(
                _GRAHA_ABBR.get(b, b.title()) for b in v["obstructing_bodies"])
        else:
            vedha_str = "clear"
        print(f"{pl:<8}{sign:<6}{house:>6}  {verdict:<12}{av_str:<16}{vedha_str}")

    if result["nodes"]:
        print("-" * 78)
        print("Nodes (transit house only — gochara verdict disputed, not emitted):")
        for n in result["nodes"]:
            nm_abbr = _NODE_ABBR.get(n["planet"], n["planet"].title())
            print(f"  {nm_abbr:<6}{_SIGN_ABBR[n['transit_sign'] - 1]:<6}"
                  f"{_ordinal(n['house_from_reference'])} from {ref['kind']}")
    print("=" * 78)
    return 0


# --------------------------------------------------------------------------- #
# shadbala
# --------------------------------------------------------------------------- #
def _parse_shadbala_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="astrova-shadbala",
        description="Astrova Shadbala (six-fold planetary strength) for a birth (debug mode)")
    p.add_argument("--date", required=True, help="birth date YYYY-MM-DD")
    p.add_argument("--time", required=True, help="birth time HH:MM or HH:MM:SS (local)")
    p.add_argument("--lat", required=True, type=float, help="latitude (+N/-S)")
    p.add_argument("--lon", required=True, type=float, help="longitude (+E/-W)")
    p.add_argument("--tz", required=True, help="IANA timezone, e.g. Asia/Kolkata")
    p.add_argument("--place", default=None, help="human-readable place label")
    p.add_argument("--accuracy", default="exact", choices=("exact", "approximate", "unknown"))
    p.add_argument("--fold", default=0, type=int, choices=(0, 1),
                   help="DST ambiguity selector (0=first/DST, 1=second/standard)")
    p.add_argument("--json", action="store_true",
                   help="emit the full six-fold breakdown as JSON instead of a table")
    return p.parse_args(argv)


def shadbala(argv=None) -> int:
    """Print the Shadbala (six-fold strength) table for a birth.

    HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable —
    positions, houses and REAL speeds all come from a genuine calculation, never
    a guess. Requires the Sun and Moon (Paksha/Kala) and a house per graha; the
    service refuses to fabricate a missing one.

    Reminder on integrity: Drik bala (degree-based) is NOT yet implemented, so
    every total is reported INCOMPLETE (never faked); Sun/Moon Cheshta is None
    (classically from Ayana/Paksha); and the Kala day/night, weekday and hora
    lords are CLOCK-time approximations. The undisputed pieces (Naisargika,
    Kendradi, Dig strong-houses, Uccha) are asserted at import; all
    convention-flagged pieces await stage-1 cross-check
    (see shadbala.conventions()['verification'])."""
    a = _parse_shadbala_args(argv)
    load_dotenv()                        # honor .env before reading config (no-op if absent)
    config = CalculationConfig.from_env()
    try:
        birth = _build_birth(a)
        # dasha_levels=0 → skip the dasha timeline; we only need positions here.
        chart = calculate_chart(birth, config=config, dasha_levels=0)
    except AstrovaEphemerisError as e:
        print(f"HARD-FAIL ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    try:
        result = _service_shadbala(chart)
    except ValueError as e:                # missing Sun/Moon/house — never fabricate
        print(f"HARD-FAIL (incomplete chart): {e}", file=sys.stderr)
        return 1

    m = chart.meta
    if a.json:
        import json
        payload = {
            "conventions": result["conventions"],
            "meta": {"local": m.local_iso, "utc": m.utc_iso, "ayanamsha": m.ayanamsha_name},
            "time_context": result["time_context"],
            "grahas": result["grahas"],
            "ranking": result["ranking"],
            "missing": result["missing"],
            "excluded": result["excluded"],
        }
        print(json.dumps(payload, indent=2))
        return 0

    tc = result["time_context"]
    print("=" * 88)
    print("ASTROVA — Shadbala (six-fold strength, virupas; 60 virupa = 1 rupa)")
    print("=" * 88)
    print(f"birth    : {a.place or '(no label)'}   local {m.local_iso}  ->  UTC {m.utc_iso}")
    print(f"ayanamsha: {m.ayanamsha_name} ({m.ayanamsha_value_deg:.6f}°)")
    print(f"time-ctx : weekday lord {tc['weekday_lord'].title()}, hora lord "
          f"{tc['hora_lord'].title()}, {'day' if tc['is_daytime'] else 'night'} "
          f"portion {tc['day_night_portion'] + 1}/3  (clock-time approximation)")
    print("NOTE: Drik bala not yet implemented → totals are INCOMPLETE (never faked);")
    print("      Sun/Moon Cheshta is None; Kala lords are clock-time approximations.")
    print("-" * 88)
    header = (f"{'Planet':<8}{'Sthana':>8}{'Dig':>7}{'Kala':>8}{'Cheshta':>9}"
              f"{'Naisrg':>8}{'Drik':>6}{'Total':>9}{'Rupas':>8}")
    print(header)
    print("-" * 88)

    def _cell(v):
        return "—" if v is None else f"{v:.1f}"

    for g in result["grahas"]:
        pl = _GRAHA_ABBR.get(g["planet"], g["planet"].title())
        print(f"{pl:<8}{g['sthana']['total']:>8.1f}{g['dig_bala']:>7.1f}"
              f"{g['kala']['total']:>8.1f}{_cell(g['cheshta_bala']):>9}"
              f"{g['naisargika_bala']:>8.2f}{_cell(g['drik_bala']):>6}"
              f"{g['total']['total_virupas']:>9.1f}{g['total']['total_rupas']:>8.2f}")

    print("-" * 88)
    print("Ranking (strongest first, by virupas):  " + "  ".join(
        f"{_GRAHA_ABBR.get(r['planet'], r['planet'].title())} {r['total_rupas']:.2f}R"
        for r in result["ranking"]))
    if result["missing"]:
        print("Missing (not computed, not fabricated): "
              + ", ".join(result["missing"]))
    print(f"Excluded: {', '.join(result['excluded']['bodies']) or '—'} "
          f"({result['excluded']['reason']})")
    print("=" * 88)
    return 0


# --------------------------------------------------------------------------- #
# yogas / doshas
# --------------------------------------------------------------------------- #
def _parse_yogas_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="astrova-yogas",
        description="Astrova classical yoga/dosha PATTERN detection for a birth "
                    "(structural presence only — never interpretation)")
    p.add_argument("--date", required=True, help="birth date YYYY-MM-DD")
    p.add_argument("--time", required=True, help="birth time HH:MM or HH:MM:SS (local)")
    p.add_argument("--lat", required=True, type=float, help="latitude (+N/-S)")
    p.add_argument("--lon", required=True, type=float, help="longitude (+E/-W)")
    p.add_argument("--tz", required=True, help="IANA timezone, e.g. Asia/Kolkata")
    p.add_argument("--place", default=None, help="human-readable place label")
    p.add_argument("--accuracy", default="exact", choices=("exact", "approximate", "unknown"))
    p.add_argument("--fold", default=0, type=int, choices=(0, 1),
                   help="DST ambiguity selector (0=first/DST, 1=second/standard)")
    p.add_argument("--mangal-no-second", action="store_true",
                   help="drop the disputed 2nd house from the Manglik set "
                        "(default includes it, flagged)")
    p.add_argument("--include-nodes", action="store_true",
                   help="count Rahu/Ketu in the Moon-based yogas "
                        "(default OFF, flagged)")
    p.add_argument("--json", action="store_true",
                   help="emit the full yoga/dosha payload as JSON instead of a report")
    return p.parse_args(argv)


def yogas(argv=None) -> int:
    """Print the classical yoga/dosha PATTERN report for a birth.

    Detects the STRUCTURAL presence of named combinations (Pancha-Mahapurusha,
    Gaja-Kesari, Budha-Aditya, Chandra-Mangala, Sunapha/Anapha/Durudhara,
    Kemadruma, Adhi, Parivartana; Manglik/Kuja and Kaal-Sarp doshas). It reports
    geometry only — NEVER what a pattern means for a person (interpretation is
    the reviewed rule/AI layer).

    HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable —
    every sign, house and node longitude comes from a genuine calculation, never
    a guess. Requires the Moon, and a house for any present Mahapurusha graha;
    the service refuses to fabricate either.

    Integrity: the UNDISPUTED tier (kendra houses, the Mahapurusha map, sign
    lordship) is asserted at import; the convention-flagged detectors (Mangal
    house set/reference, node inclusion, Kaal-Sarp validity, Adhi strictness)
    are reproduced from documented sources and await stage-1 independent
    cross-check. Raja/Dhana yogas, Neecha-Bhanga and Sade Sati are DEFERRED,
    never faked (see yogas.conventions())."""
    a = _parse_yogas_args(argv)
    load_dotenv()                        # honor .env before reading config (no-op if absent)
    config = CalculationConfig.from_env()
    try:
        birth = _build_birth(a)
        # dasha_levels=0 → skip the dasha timeline; we only need positions here.
        chart = calculate_chart(birth, config=config, dasha_levels=0)
    except AstrovaEphemerisError as e:
        print(f"HARD-FAIL ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    try:
        result = _service_yogas(
            chart,
            mangal_include_second=not a.mangal_no_second,
            include_nodes_in_moon_yogas=a.include_nodes,
        )
    except ValueError as e:                # missing Moon / house — never fabricate
        print(f"HARD-FAIL (incomplete chart): {e}", file=sys.stderr)
        return 1

    m = chart.meta
    if a.json:
        import json
        payload = {
            "conventions": result["conventions"],
            "meta": {"local": m.local_iso, "utc": m.utc_iso,
                     "ayanamsha": m.ayanamsha_name},
            "positions": result["positions"],
            "yogas": result["yogas"],
            "doshas": result["doshas"],
            "summary": result["summary"],
            "missing": result["missing"],
            "deferred": result["deferred"],
        }
        print(json.dumps(payload, indent=2))
        return 0

    yg, dsh = result["yogas"], result["doshas"]

    def _title(body: str) -> str:
        return body.title()

    def _yn(present) -> str:
        if present is None:
            return "n/a"
        return "yes" if present else "no"

    def _reason(entry: dict) -> str:
        r = entry.get("reason")
        return f"  (requires {r.split('requires', 1)[-1].strip()})" if r and "requires" in r else ""

    print("=" * 76)
    print("ASTROVA — Yogas & Doshas (classical PATTERN detection; presence only)")
    print("=" * 76)
    print(f"birth    : {a.place or '(no label)'}   local {m.local_iso}  ->  UTC {m.utc_iso}")
    print(f"ayanamsha: {m.ayanamsha_name} ({m.ayanamsha_value_deg:.6f}°)")
    print("NOTE: structural presence only — NO interpretation. Convention-flagged")
    print("      detectors (Mangal set/reference, Kaal-Sarp, node inclusion, Adhi")
    print("      strictness) await stage-1 cross-check. Deferred, never faked:")
    print("      Raja/Dhana yogas, Neecha-Bhanga, Sade Sati.")
    print("-" * 76)
    print("Yogas present : " + (", ".join(result["summary"]["yogas_present"]) or "—"))
    print("Doshas present: " + (", ".join(result["summary"]["doshas_present"]) or "—"))
    print("-" * 76)

    # Pancha Mahapurusha
    mp = yg["pancha_mahapurusha"]["detail"]
    print("Pancha Mahapurusha:")
    if mp:
        for f in mp:
            print(f"  {f['yoga']:<9}{_title(f['planet']):<9}"
                  f"{f['dignity'].replace('_', ' '):<9}"
                  f"{_ordinal(f['house_from_lagna'])} from Lagna")
    else:
        print("  —")

    # Moon-based / conjunction yogas
    print("Moon-based & conjunction:")
    gaja = yg["gaja_kesari"]
    gaja_extra = (f"  (Jupiter {_ordinal(gaja['jupiter_house_from_moon'])} from Moon)"
                  if gaja.get("present") else _reason(gaja))
    print(f"  Gaja-Kesari    : {_yn(gaja.get('present'))}{gaja_extra}")
    print(f"  Budha-Aditya   : {_yn(yg['budha_aditya'].get('present'))}"
          f"{_reason(yg['budha_aditya'])}")
    print(f"  Chandra-Mangala: {_yn(yg['chandra_mangala'].get('present'))}"
          f"{_reason(yg['chandra_mangala'])}")
    sun_extra = ("  (" + ", ".join(_title(b) for b in yg["sunapha"]["planets"]) + ")"
                 if yg["sunapha"]["present"] else "")
    ana_extra = ("  (" + ", ".join(_title(b) for b in yg["anapha"]["planets"]) + ")"
                 if yg["anapha"]["present"] else "")
    print(f"  Sunapha        : {_yn(yg['sunapha']['present'])}{sun_extra}")
    print(f"  Anapha         : {_yn(yg['anapha']['present'])}{ana_extra}")
    print(f"  Durudhara      : {_yn(yg['durudhara']['present'])}")
    adhi = yg["adhi"]
    if adhi["present_strict"]:
        adhi_str = "yes (strict: 6th/7th/8th all tenanted)"
    elif adhi["present_lenient"]:
        adhi_str = "partial (lenient: some of 6th/7th/8th; strict reading is no)"
    else:
        adhi_str = "no"
    print(f"  Adhi           : {adhi_str}")

    # Parivartana
    print("Parivartana (mutual sign exchange):")
    if yg["parivartana"]:
        for pair in yg["parivartana"]:
            a1, b1 = pair["planets"]
            s = pair["signs"]
            print(f"  {_title(a1)} <-> {_title(b1)}  "
                  f"({_SIGN_ABBR[s[a1] - 1]}/{_SIGN_ABBR[s[b1] - 1]})")
    else:
        print("  —")

    # Doshas
    print("-" * 76)
    print("Doshas:")
    mangal = dsh["mangal"]
    if isinstance(mangal, dict) and mangal.get("per_reference"):
        hs = mangal["house_set"]
        second = "2nd incl." if mangal["include_second"] else "2nd dropped"
        print(f"  Mangal (Manglik): house set {{{','.join(str(h) for h in hs)}}} ({second})")
        for ref in ("lagna", "moon", "venus"):
            v = mangal["per_reference"].get(ref)
            if v is None:
                continue
            verdict = "MANGLIK" if v["manglik"] else "clear"
            print(f"     from {ref:<6}: {_ordinal(v['mars_house']):>4}   {verdict}")
    else:
        print(f"  Mangal (Manglik): n/a{_reason(mangal)}")

    kaal = dsh["kaal_sarp"]
    if kaal.get("determinable"):
        side = kaal.get("side") or "—"
        bnd = "  [boundary conjunction on a node]" if kaal.get("boundary_conjunction") else ""
        print(f"  Kaal-Sarp       : {_yn(kaal.get('present'))}  (side {side}){bnd}")
    else:
        print(f"  Kaal-Sarp       : not determinable{_reason(kaal)}")

    kem = dsh["kemadruma"]
    kem_extra = ("  (Moon conjunct " +
                 ", ".join(_title(b) for b in kem["conjunct_moon"]) + ")"
                 if kem.get("conjunct_moon") else "")
    print(f"  Kemadruma       : {_yn(kem['present'])}{kem_extra}")

    print("-" * 76)
    if result["missing"]:
        print("Missing (not computed, not fabricated): "
              + ", ".join(result["missing"]))
    else:
        print("Missing (not computed, not fabricated): —")
    print("=" * 76)
    return 0


# --------------------------------------------------------------------------- #
# report (composite capstone)
# --------------------------------------------------------------------------- #
def _parse_report_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="astrova-report",
        description="Astrova composite natal report — runs every applicable "
                    "deterministic engine over one chart and emits one "
                    "structured document (pure composition; no interpretation)")
    p.add_argument("--date", required=True, help="birth date YYYY-MM-DD")
    p.add_argument("--time", required=True, help="birth time HH:MM or HH:MM:SS (local)")
    p.add_argument("--lat", required=True, type=float, help="latitude (+N/-S)")
    p.add_argument("--lon", required=True, type=float, help="longitude (+E/-W)")
    p.add_argument("--tz", required=True, help="IANA timezone, e.g. Asia/Kolkata")
    p.add_argument("--place", default=None, help="human-readable place label")
    p.add_argument("--accuracy", default="exact", choices=("exact", "approximate", "unknown"))
    p.add_argument("--fold", default=0, type=int, choices=(0, 1),
                   help="DST ambiguity selector (0=first/DST, 1=second/standard)")
    # section selection
    p.add_argument("--sections", default=None,
                   help="comma-separated subset of "
                        + ",".join(_report.DERIVED_SECTIONS)
                        + " (default: all)")
    p.add_argument("--vargas", default=None,
                   help="comma-separated Shodasavarga subset for the vargas "
                        "section, e.g. D1,D9 (default: full Shodasavarga)")
    # engine pass-through options (mirror the individual commands)
    p.add_argument("--node-aspects", default=_aspects.DEFAULT_NODE_ASPECTS,
                   choices=("seventh_only", "five_seven_nine", "none"),
                   help="disputed Rahu/Ketu aspect convention for the aspects section")
    p.add_argument("--mangal-no-second", action="store_true",
                   help="drop the disputed 2nd house from the Manglik set (yogas)")
    p.add_argument("--include-nodes", action="store_true",
                   help="count Rahu/Ketu in the Moon-based yogas (default OFF)")
    p.add_argument("--gochara-reference", default="moon", choices=("moon", "ascendant"),
                   help="count transits from the natal Moon (default) or Lagna")
    # transit moment (gochara section); defaults to NOW at the natal place/tz
    p.add_argument("--with-transits", action="store_true",
                   help="also build a transit chart (at now, or the --transit-* "
                        "overrides) so the gochara section can be computed")
    p.add_argument("--transit-date", default=None,
                   help="transit date YYYY-MM-DD (default: today in the transit tz)")
    p.add_argument("--transit-time", default=None,
                   help="transit time HH:MM[:SS] (default: now in the transit tz)")
    p.add_argument("--transit-tz", default=None,
                   help="transit IANA timezone (default: the natal tz)")
    p.add_argument("--transit-lat", default=None, type=float,
                   help="transit latitude (default: natal lat)")
    p.add_argument("--transit-lon", default=None, type=float,
                   help="transit longitude (default: natal lon)")
    p.add_argument("--json", action="store_true",
                   help="emit the FULL structured report as JSON (the AI-layer "
                        "contract) instead of the human-readable summary")
    p.add_argument("--validate", action="store_true",
                   help="validate the composed report against the frozen envelope "
                        "contract (report_contract) before emitting; exit 3 on any "
                        "violation")
    return p.parse_args(argv)


def report(argv=None) -> int:
    """Print the composite natal report — the deterministic capstone.

    Runs every applicable engine (vargas, aspects, dignities, ashtakavarga,
    shadbala, yogas, and — with --with-transits — gochara) over ONE chart and
    assembles a single structured document plus an aggregated integrity block.
    This is pure COMPOSITION: it adds no astronomical data and no interpretation;
    each section is produced by an already-built, separately-verified engine and
    keeps its own verification status.

    HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable —
    the underlying chart(s) come from a genuine calculation, never a guess. A
    section whose engine cannot compute for this chart (e.g. Ashtakavarga on a
    chart missing a graha, or gochara without --with-transits) is reported as
    unavailable with a reason, never fabricated, and does not abort the rest.

    Default output is a human-readable SUMMARY (highlights + section availability
    + verification status). Use --json for the full structured document — which
    is exactly what the reviewed rule/AI layer consumes.

    Integrity reminder: every derived layer currently carries convention-flagged
    rules awaiting stage-1 independent cross-check; the report surfaces that per
    section rather than hiding it (see report.conventions() and each section's
    conventions())."""
    a = _parse_report_args(argv)
    load_dotenv()                        # honor .env before reading config (no-op if absent)
    config = CalculationConfig.from_env()

    include = None
    if a.sections:
        include = [s.strip() for s in a.sections.split(",") if s.strip()]
        unknown = sorted(set(s.lower() for s in include) - set(_report.DERIVED_SECTIONS))
        if unknown:
            print(f"unknown --sections value(s): {', '.join(unknown)}; expected a "
                  f"subset of {', '.join(_report.DERIVED_SECTIONS)}", file=sys.stderr)
            return 2
    vargas = None
    if a.vargas:
        vargas = [v.strip() for v in a.vargas.split(",") if v.strip()]

    try:
        birth = _build_birth(a)
        # The report is the full picture, so KEEP the dasha timeline (unlike the
        # single-purpose commands that pass dasha_levels=0).
        chart = calculate_chart(birth, config=config)
        transit = None
        if a.with_transits:
            transit = calculate_chart(_resolve_transit_birth(a), config=config,
                                      dasha_levels=0)
    except AstrovaEphemerisError as e:
        print(f"HARD-FAIL ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    try:
        result = _service_full_report(
            chart, transit_chart=transit, include=include, vargas=vargas,
            node_aspects=a.node_aspects,
            mangal_include_second=not a.mangal_no_second,
            include_nodes_in_moon_yogas=a.include_nodes,
            gochara_reference=a.gochara_reference,
        )
    except ValueError as e:                # bad --sections after normalization
        print(f"HARD-FAIL (bad request): {e}", file=sys.stderr)
        return 2

    if a.validate:
        violations = _report_contract.validate_report(result)
        if violations:
            print(f"REPORT CONTRACT VIOLATION (envelope v"
                  f"{_report_contract.REPORT_CONTRACT_VERSION}); "
                  f"{len(violations)} issue(s):", file=sys.stderr)
            for v in violations:
                print(f"  - {v}", file=sys.stderr)
            return 3

    if a.json:
        import json
        print(json.dumps(result, indent=2))
        return 0

    m = chart.meta
    sections = result["sections"]
    verification = result["verification"]

    print("=" * 78)
    print("ASTROVA — Composite Natal Report (deterministic capstone)")
    print("=" * 78)
    print(f"birth    : {a.place or '(no label)'}   local {m.local_iso}  ->  UTC {m.utc_iso}")
    print(f"ayanamsha: {m.ayanamsha_name} ({m.ayanamsha_value_deg:.6f}°)")
    print(f"report v : {result['report_version']}")
    print("NOTE: pure composition — NO new astronomical data, NO interpretation.")
    print("      Every section is produced by a separately-verified engine and")
    print("      keeps its own status. Run with --json for the full document.")
    print("-" * 78)

    print("Highlights (factual restatements only):")
    if result["highlights"]:
        for h in result["highlights"]:
            print(f"  • {h}")
    else:
        print("  —")
    print("-" * 78)

    print("Sections:")
    for key in _report.DERIVED_SECTIONS:
        sec = sections.get(key)
        if sec is None:
            print(f"  {key:<13} (not requested)")
        elif isinstance(sec, dict) and "conventions" in sec:
            print(f"  {key:<13} available")
        else:
            reason = sec.get("reason", "unavailable") if isinstance(sec, dict) else "unavailable"
            print(f"  {key:<13} unavailable — {reason}")
    print("-" * 78)

    print("Integrity / verification:")
    pending = verification["pending_stage1_crosscheck"]
    print("  pending stage-1 independent cross-check: "
          + (", ".join(pending) if pending else "none"))
    deferred = verification["deferred"]
    if deferred:
        names = ", ".join(sorted({d["name"] for d in deferred if d.get("name")}))
        print(f"  deferred (not computed, never fabricated): {names}")
    else:
        print("  deferred (not computed, never fabricated): none")
    if a.validate:
        print(f"  envelope contract: VALID (v{_report_contract.REPORT_CONTRACT_VERSION})")
    print("=" * 78)
    return 0

