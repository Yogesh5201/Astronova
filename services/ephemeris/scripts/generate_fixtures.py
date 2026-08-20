#!/usr/bin/env python3
"""
Populate fixture `expected` values from a REAL Swiss Ephemeris run.

Reads every fixture in fixtures/pending/, calculates it with the actual engine,
and writes a filled copy to fixtures/generated/ with:

    verification.status = "pending_verification"

Generated values are NOT yet trustworthy. Stage 2 of the verification strategy
requires a human to cross-check them against an INDEPENDENT authoritative source
(JPL Horizons, a published ephemeris, or trusted Jyotish software), record the
source in verification.source, then promote the file to fixtures/golden/ with
status "frozen_golden". Only golden fixtures gate regressions.

This script HARD-FAILS (writes nothing) if Swiss Ephemeris is unavailable.

Usage (services/ephemeris/):  python scripts/generate_fixtures.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.config import CalculationConfig
from astrova_ephemeris.contract import BirthData
from astrova_ephemeris.service import calculate_chart
from astrova_ephemeris.errors import AstrovaEphemerisError
from astrova_ephemeris.envfile import load_dotenv

HERE = os.path.dirname(__file__)
PENDING = os.path.abspath(os.path.join(HERE, "..", "fixtures", "pending"))
GENERATED = os.path.abspath(os.path.join(HERE, "..", "fixtures", "generated"))


def birth_from_fixture(fx: dict) -> BirthData:
    b = fx["birth"]
    y, mo, d = (int(x) for x in b["date"].split("-"))
    parts = [int(x) for x in b["local_time"].split(":")]
    hh, mm = parts[0], (parts[1] if len(parts) > 1 else 0)
    ss = parts[2] if len(parts) > 2 else 0
    return BirthData(y, mo, d, hh, mm, ss, latitude=b["latitude"], longitude=b["longitude"],
                     iana_timezone=b["iana_timezone"],
                     time_accuracy=b.get("time_accuracy", "exact"),
                     place_label=b.get("place"), fold=b.get("fold", 0))


def config_from_fixture(fx: dict) -> CalculationConfig:
    c = fx["calculation_config"]
    return CalculationConfig(zodiac=c["zodiac"], ayanamsha=c["ayanamsha"],
                             house_system=c["house_system"], node_type=c["node_type"])


def fill_expected(fx: dict, chart) -> dict:
    by = {p.body_id: p for p in chart.planets}
    moon = by["moon"]
    fx["expected"] = {
        "utc": chart.meta.utc_iso,
        "julian_day": chart.meta.julian_day_ut,
        "ayanamsha": chart.meta.ayanamsha_value_deg,
        "sun_longitude": by["sun"].sidereal_longitude,
        "moon_longitude": moon.sidereal_longitude,
        "mars_longitude": by["mars"].sidereal_longitude,
        "jupiter_longitude": by["jupiter"].sidereal_longitude,
        "saturn_longitude": by["saturn"].sidereal_longitude,
        "rahu_longitude": by["rahu"].sidereal_longitude,
        "ketu_longitude": by["ketu"].sidereal_longitude,
        "lagna": chart.ascendant.sidereal_longitude,
        "rashi": chart.ascendant.sign.name,          # lagna rashi
        "moon_rashi": moon.sign.name,                # janma rashi (Moon sign)
        "nakshatra": moon.nakshatra.name,            # janma nakshatra (Moon)
        "nakshatra_pada": moon.nakshatra.pada,
        "houses": {str(h.house): h.sidereal_longitude for h in chart.houses},
        "dashas": None,                               # populated once dasha engine lands
    }
    fx["verification"] = {
        "status": "pending_verification",
        "source": None,
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "notes": (fx.get("verification", {}).get("notes", "") +
                  " | expected values generated from engine; require independent cross-check."),
    }
    return fx


def main() -> int:
    dotenv_path = load_dotenv()          # honor .env so ASTROVA_EPHE_PATH is set (no-op if absent)
    print(f".env loaded: {dotenv_path or '(none found — using process env / defaults)'}")
    os.makedirs(GENERATED, exist_ok=True)
    files = sorted(f for f in os.listdir(PENDING) if f.endswith(".json"))
    if not files:
        print("no pending fixtures found.")
        return 0
    try:
        for fname in files:
            with open(os.path.join(PENDING, fname), encoding="utf-8") as fh:
                fx = json.load(fh)
            chart = calculate_chart(birth_from_fixture(fx), config=config_from_fixture(fx))
            fx = fill_expected(fx, chart)
            out = os.path.join(GENERATED, fname)
            with open(out, "w", encoding="utf-8") as fh:
                json.dump(fx, fh, indent=2, ensure_ascii=False)
            print(f"generated {fname}  (status=pending_verification)")
    except AstrovaEphemerisError as e:
        print(f"HARD-FAIL ({type(e).__name__}): {e}", file=sys.stderr)
        print("No fixtures written. Fix the dependency before generating.", file=sys.stderr)
        return 1
    print(f"\nWrote {len(files)} fixtures to {GENERATED}")
    print("NEXT: cross-check each against an independent reference, set "
          "verification.source, then move to fixtures/golden/ as frozen_golden.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
