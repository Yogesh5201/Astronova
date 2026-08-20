"""
Stage-2 golden regression tests.

These compare the LIVE engine against frozen reference values in
fixtures/golden/ within the numeric tolerances stored in each fixture.

Two guards, both of which SKIP LOUDLY (never silently pass):
  1. If Swiss Ephemeris (pyswisseph) is not importable, every test is skipped
     with a clear reason — a skip is reported distinctly from a pass and never
     counts as success.
  2. If there are no frozen_golden fixtures yet, the tests skip with guidance to
     run generate_fixtures.py and independently verify the results first.

Tolerances come from the fixture and are treated as a ceiling: per the spec we
NEVER widen a tolerance just to make a test pass.
"""
from __future__ import annotations

import glob
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# --- Guard 1: is Swiss Ephemeris actually available? ------------------------
try:
    import swisseph as _swe  # noqa: F401  (pyswisseph)
    HAS_SWE = True
    SWE_REASON = ""
except Exception as _exc:  # noqa: BLE001
    HAS_SWE = False
    SWE_REASON = (
        f"pyswisseph not importable ({_exc!r}). Install it "
        f"(pip install pyswisseph) and provide .se1 data files, then re-run. "
        f"This suite is SKIPPED — not passed."
    )

GOLDEN_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "fixtures", "golden"))


def _load_golden():
    if not os.path.isdir(GOLDEN_DIR):
        return []
    out = []
    for path in sorted(glob.glob(os.path.join(GOLDEN_DIR, "*.json"))):
        with open(path, encoding="utf-8") as fh:
            fx = json.load(fh)
        if fx.get("verification", {}).get("status") == "frozen_golden" and fx.get("expected"):
            out.append((os.path.basename(path), fx))
    return out


GOLDEN = _load_golden()
NO_GOLDEN_REASON = (
    f"no frozen_golden fixtures in {GOLDEN_DIR}. Run scripts/generate_fixtures.py, "
    f"independently cross-check the values, set verification.source, then promote "
    f"them to fixtures/golden/ with status 'frozen_golden'. SKIPPED — not passed."
)


def _ang_diff_deg(a: float, b: float) -> float:
    d = abs((a - b) % 360.0)
    return min(d, 360.0 - d)


@unittest.skipUnless(HAS_SWE, SWE_REASON)
@unittest.skipUnless(GOLDEN, NO_GOLDEN_REASON)
class TestGoldenRegression(unittest.TestCase):
    def test_each_golden_fixture_matches(self):
        from astrova_ephemeris.config import CalculationConfig
        from astrova_ephemeris.contract import BirthData
        from astrova_ephemeris.service import calculate_chart

        for name, fx in GOLDEN:
            with self.subTest(fixture=name):
                b = fx["birth"]
                y, mo, d = (int(x) for x in b["date"].split("-"))
                parts = [int(x) for x in b["local_time"].split(":")]
                hh, mm = parts[0], (parts[1] if len(parts) > 1 else 0)
                ss = parts[2] if len(parts) > 2 else 0
                birth = BirthData(y, mo, d, hh, mm, ss,
                                  latitude=b["latitude"], longitude=b["longitude"],
                                  iana_timezone=b["iana_timezone"],
                                  time_accuracy=b.get("time_accuracy", "exact"),
                                  place_label=b.get("place"), fold=b.get("fold", 0))
                c = fx["calculation_config"]
                cfg = CalculationConfig(zodiac=c["zodiac"], ayanamsha=c["ayanamsha"],
                                        house_system=c["house_system"], node_type=c["node_type"])
                exp = fx["expected"]
                tol = fx["tolerances"]
                lon_tol = tol["longitude_arcsec"] / 3600.0
                ayan_tol = tol["ayanamsha_arcsec"] / 3600.0
                jd_tol = tol["julian_day"]

                chart = calculate_chart(birth, config=cfg)
                by = {p.body_id: p for p in chart.planets}

                if exp.get("utc") is not None:
                    self.assertEqual(chart.meta.utc_iso, exp["utc"], f"{name}: UTC")
                if exp.get("julian_day") is not None:
                    self.assertLessEqual(abs(chart.meta.julian_day_ut - exp["julian_day"]),
                                         jd_tol, f"{name}: julian_day")
                if exp.get("ayanamsha") is not None:
                    self.assertLessEqual(abs(chart.meta.ayanamsha_value_deg - exp["ayanamsha"]),
                                         ayan_tol, f"{name}: ayanamsha")

                for body, key in (("sun", "sun_longitude"), ("moon", "moon_longitude"),
                                  ("mars", "mars_longitude"), ("jupiter", "jupiter_longitude"),
                                  ("saturn", "saturn_longitude"), ("rahu", "rahu_longitude"),
                                  ("ketu", "ketu_longitude")):
                    if exp.get(key) is not None:
                        self.assertLessEqual(
                            _ang_diff_deg(by[body].sidereal_longitude, exp[key]),
                            lon_tol, f"{name}: {body} longitude")

                if exp.get("lagna") is not None:
                    self.assertLessEqual(
                        _ang_diff_deg(chart.ascendant.sidereal_longitude, exp["lagna"]),
                        lon_tol, f"{name}: lagna")
                if exp.get("nakshatra") is not None:
                    self.assertEqual(by["moon"].nakshatra.name, exp["nakshatra"],
                                     f"{name}: janma nakshatra")
                if exp.get("nakshatra_pada") is not None:
                    self.assertEqual(by["moon"].nakshatra.pada, exp["nakshatra_pada"],
                                     f"{name}: janma pada")


if __name__ == "__main__":
    unittest.main()
