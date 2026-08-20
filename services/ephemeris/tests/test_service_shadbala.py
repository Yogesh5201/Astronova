"""
Integration tests for service.shadbala — the opt-in six-fold strength entry
point. Offline: builds a complete StructuredChart with the test builders (no
Swiss Ephemeris) and checks the wiring, per-source breakdown, the honest
incomplete-total reporting (Drik omitted; Sun/Moon Cheshta None), real-speed
Cheshta, ranking, hard-fails, and JSON-serializability.
"""
from __future__ import annotations

import json
import os
import sys
import unittest
from dataclasses import replace

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))  # for _builders when run directly

from astrova_ephemeris import service
from astrova_ephemeris import shadbala as sb
from astrova_ephemeris import vedic_math as vm
from astrova_ephemeris.config import CalculationConfig
from astrova_ephemeris.contract import StructuredChart
from _builders import make_planet, make_angle, make_houses, make_meta

_DISPLAY = {"sun": "Sun", "moon": "Moon", "mars": "Mars", "mercury": "Mercury",
            "jupiter": "Jupiter", "venus": "Venus", "saturn": "Saturn",
            "rahu": "Rahu", "ketu": "Ketu"}

# A fixed birth dict (Kala bala needs year/month/day + clock time). 1990-01-01
# is a Monday (→ Moon is the weekday lord) at local noon (daytime).
_BIRTH = {"year": 1990, "month": 1, "day": 1, "hour": 12, "minute": 0,
          "second": 0, "latitude": 28.6, "longitude": 77.2,
          "iana_timezone": "Asia/Kolkata", "time_accuracy": "exact",
          "place_label": None, "fold": 0}


def make_full_chart(asc_lon, planet_specs, *, birth=None):
    """Complete StructuredChart from {body_id: longitude} or {body_id: (lon, speed)}.
    No Swiss Ephemeris — positions/speeds placed directly."""
    config = CalculationConfig()
    planets = []
    for bid, spec in planet_specs.items():
        lon, speed = spec if isinstance(spec, tuple) else (spec, 1.0)
        planets.append(make_planet(bid, _DISPLAY[bid], lon, asc_lon=asc_lon, speed=speed))
    return StructuredChart(
        birth=_BIRTH if birth is None else birth,
        meta=make_meta(config),
        ascendant=make_angle(asc_lon), midheaven=make_angle(10.0),
        planets=planets, houses=make_houses(asc_lon),
    )


# Full chart: all seven classical grahas + nodes. Saturn retrograde (speed<0).
CHART = make_full_chart(100.0, {
    "sun": 280.0, "moon": 45.0, "mars": 120.0, "mercury": 268.0,
    "jupiter": 200.0, "venus": 310.0, "saturn": (300.0, -0.08),
    "rahu": 50.0, "ketu": 230.0,
})


class TestShadbalaService(unittest.TestCase):
    def setUp(self):
        self.result = service.shadbala(CHART)

    def test_covers_seven_classical_grahas(self):
        planets = [g["planet"] for g in self.result["grahas"]]
        self.assertEqual(set(planets), set(sb.SHADBALA_GRAHAS))

    def test_no_missing_when_complete(self):
        self.assertEqual(self.result["missing"], [])

    def test_nodes_excluded(self):
        self.assertEqual(set(self.result["excluded"]["bodies"]), {"rahu", "ketu"})

    def test_each_total_sums_its_present_sources(self):
        for g in self.result["grahas"]:
            present = {
                "sthana": g["sthana"]["total"], "dig": g["dig_bala"],
                "kala": g["kala"]["total"], "cheshta": g["cheshta_bala"],
                "naisargika": g["naisargika_bala"], "drik": g["drik_bala"],
            }
            expected = round(sum(v for v in present.values() if v is not None), 2)
            self.assertAlmostEqual(g["total"]["total_virupas"], expected, places=2, msg=g["planet"])
            self.assertAlmostEqual(
                g["total"]["total_rupas"], round(expected / 60.0, 3), places=3)

    def test_drik_always_omitted_so_totals_incomplete(self):
        for g in self.result["grahas"]:
            self.assertIsNone(g["drik_bala"])
            self.assertIn("drik", g["total"]["sources_omitted"])
            self.assertFalse(g["total"]["complete"])

    def test_sun_and_moon_cheshta_is_none(self):
        for g in self.result["grahas"]:
            if g["planet"] in ("sun", "moon"):
                self.assertIsNone(g["cheshta_bala"])
                self.assertIn("cheshta", g["total"]["sources_omitted"])

    def test_retrograde_saturn_cheshta_is_sixty(self):
        sat = next(g for g in self.result["grahas"] if g["planet"] == "saturn")
        self.assertEqual(sat["cheshta_bala"], 60.0)
        self.assertIn("cheshta", sat["total"]["sources_included"])

    def test_naisargika_matches_pure_constant(self):
        for g in self.result["grahas"]:
            self.assertEqual(g["naisargika_bala"], sb.naisargika_bala(g["planet"]))

    def test_sthana_matches_pure_engine(self):
        # Cross-check one planet's Sthana against the pure aggregator.
        mars = next(g for g in self.result["grahas"] if g["planet"] == "mars")
        p = next(p for p in CHART.planets if p.body_id == "mars")
        pure = sb.sthana_bala("mars", p.sidereal_longitude, p.house)
        self.assertEqual(mars["sthana"]["total"], pure["total"])

    def test_kendradi_matches_house(self):
        for g in self.result["grahas"]:
            p = next(p for p in CHART.planets if p.body_id == g["planet"])
            self.assertEqual(g["sthana"]["components"]["kendradi"], sb.kendradi_bala(p.house))

    def test_dig_bala_in_range(self):
        for g in self.result["grahas"]:
            self.assertTrue(0.0 <= g["dig_bala"] <= 60.0)

    def test_time_context_present(self):
        tc = self.result["time_context"]
        # 1990-01-01 is a Monday → Moon is the weekday lord.
        self.assertEqual(tc["weekday_lord"], "moon")
        self.assertTrue(tc["is_daytime"])
        self.assertIn("weekday_lord", tc)
        self.assertIn("hora_lord", tc)

    def test_weekday_lord_gets_vara_bonus(self):
        moon = next(g for g in self.result["grahas"] if g["planet"] == "moon")
        self.assertEqual(moon["kala"]["components"]["vara"], 45.0)

    def test_ranking_sorted_descending(self):
        totals = [r["total_virupas"] for r in self.result["ranking"]]
        self.assertEqual(totals, sorted(totals, reverse=True))
        self.assertEqual(len(self.result["ranking"]), 7)

    def test_conventions_flags_present(self):
        self.assertEqual(self.result["conventions"]["system"], "parashari_shadbala")

    def test_json_serializable(self):
        json.dumps(self.result)

    def test_does_not_mutate_chart(self):
        before = CHART.to_dict()
        service.shadbala(CHART)
        self.assertEqual(CHART.to_dict(), before)


class TestShadbalaPartialAndHardFails(unittest.TestCase):
    def test_missing_grahas_listed_not_fabricated(self):
        chart = make_full_chart(100.0, {"sun": 280.0, "moon": 45.0, "mars": 120.0})
        res = service.shadbala(chart)
        self.assertEqual({g["planet"] for g in res["grahas"]}, {"sun", "moon", "mars"})
        self.assertEqual(set(res["missing"]), {"mercury", "jupiter", "venus", "saturn"})

    def test_no_sun_hard_fails(self):
        chart = make_full_chart(100.0, {"moon": 45.0, "mars": 120.0})
        with self.assertRaises(ValueError) as ctx:
            service.shadbala(chart)
        self.assertIn("Sun", str(ctx.exception))

    def test_no_moon_hard_fails(self):
        chart = make_full_chart(100.0, {"sun": 280.0, "mars": 120.0})
        with self.assertRaises(ValueError):
            service.shadbala(chart)

    def test_missing_house_hard_fails(self):
        # A planet with house=None (asc_lon omitted) must hard-fail, not guess.
        config = CalculationConfig()
        planets = [
            make_planet("sun", "Sun", 280.0, asc_lon=100.0),
            make_planet("moon", "Moon", 45.0, asc_lon=100.0),
            make_planet("mars", "Mars", 120.0, asc_lon=None),   # house=None
        ]
        chart = StructuredChart(
            birth=_BIRTH, meta=make_meta(config),
            ascendant=make_angle(100.0), midheaven=make_angle(10.0),
            planets=planets, houses=make_houses(100.0),
        )
        with self.assertRaises(ValueError) as ctx:
            service.shadbala(chart)
        self.assertIn("house", str(ctx.exception).lower())


if __name__ == "__main__":
    unittest.main()
