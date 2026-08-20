"""
Integration tests for service.gochara_transits — the opt-in Gochara (transit)
entry point. Offline: builds a natal and a transit StructuredChart with the test
builders (no Swiss Ephemeris) and checks the wiring, the classical verdicts,
Vedha, Ashtakavarga transit strength, JSON-serializability, and hard-fails.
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
from astrova_ephemeris import gochara as g
from astrova_ephemeris import vedic_math as vm
from astrova_ephemeris.config import CalculationConfig
from astrova_ephemeris.contract import StructuredChart
from _builders import make_planet, make_angle, make_houses, make_meta


def make_full_chart(asc_lon, planet_lons):
    """A complete StructuredChart (all seven classical grahas + nodes) from a dict
    of {body_id: longitude}. No Swiss Ephemeris — positions are placed directly."""
    config = CalculationConfig()
    display = {"sun": "Sun", "moon": "Moon", "mars": "Mars", "mercury": "Mercury",
               "jupiter": "Jupiter", "venus": "Venus", "saturn": "Saturn",
               "rahu": "Rahu", "ketu": "Ketu"}
    planets = [make_planet(bid, display[bid], lon, asc_lon=asc_lon)
               for bid, lon in planet_lons.items()]
    return StructuredChart(
        birth={}, meta=make_meta(config),
        ascendant=make_angle(asc_lon), midheaven=make_angle(10.0),
        planets=planets, houses=make_houses(asc_lon),
    )


# Natal: Moon at 45.0 => Taurus (sign index 1). All seven classical + nodes.
NATAL = make_full_chart(100.0, {
    "sun": 280.0, "moon": 45.0, "mars": 120.0, "mercury": 268.0,
    "jupiter": 200.0, "venus": 310.0, "saturn": 300.0, "rahu": 50.0, "ketu": 230.0,
})
# Transit ("current" sky): distinct positions.
TRANSIT = make_full_chart(15.0, {
    "sun": 95.0, "moon": 200.0, "mars": 15.0, "mercury": 100.0,
    "jupiter": 133.0, "venus": 60.0, "saturn": 310.0, "rahu": 5.0, "ketu": 185.0,
})


class TestGocharaService(unittest.TestCase):
    def setUp(self):
        self.result = service.gochara_transits(NATAL, TRANSIT)

    def test_reference_is_natal_moon(self):
        # Natal Moon 45.0 => Taurus => sign number 2.
        self.assertEqual(self.result["reference"], {"kind": "moon", "sign": 2})

    def test_transits_cover_seven_classical_grahas(self):
        planets = [t["planet"] for t in self.result["transits"]]
        self.assertEqual(set(planets), set(g.GOCHARA_GRAHAS))

    def test_house_and_favorable_match_pure_engine(self):
        moon_sign = vm.sign_index(45.0)   # 1 (Taurus)
        for t in self.result["transits"]:
            t_sign = t["transit_sign"] - 1
            self.assertEqual(t["house_from_reference"], g.transit_house(moon_sign, t_sign), t)
            self.assertEqual(t["favorable"], g.is_favorable_house(t["planet"], t["house_from_reference"]), t)

    def test_saturn_transit_example(self):
        # Natal Moon Taurus(1). Transit Saturn 310 => Aquarius(10). House = (10-1)%12+1 = 10.
        sat = next(t for t in self.result["transits"] if t["planet"] == "saturn")
        self.assertEqual(sat["transit_sign"], 11)          # Aquarius
        self.assertEqual(sat["house_from_reference"], 10)  # 10th from Moon
        self.assertFalse(sat["favorable"])                 # Saturn favorable only in 3,6,11

    def test_vedha_present_for_moon_reference(self):
        for t in self.result["transits"]:
            self.assertIsNotNone(t["vedha"])
            self.assertEqual(t["vedha"]["planet"], t["planet"])

    def test_ashtakavarga_strength_present_and_consistent(self):
        for t in self.result["transits"]:
            av = t["ashtakavarga"]
            self.assertIsNotNone(av)
            self.assertIn(av["classification"], ("strong", "weak", "neutral"))
            self.assertEqual(av["transit_sign"], t["transit_sign"] - 1)
            self.assertTrue(0 <= av["bindus"] <= 8)

    def test_nodes_get_house_but_no_verdict(self):
        node_ids = {n["planet"] for n in self.result["nodes"]}
        self.assertEqual(node_ids, {"rahu", "ketu"})
        for n in self.result["nodes"]:
            self.assertIn("house_from_reference", n)
            self.assertNotIn("favorable", n)

    def test_ascendant_reference(self):
        res = service.gochara_transits(NATAL, TRANSIT, reference="ascendant")
        # Natal ascendant 100.0 => Cancer(3) => sign number 4.
        self.assertEqual(res["reference"], {"kind": "ascendant", "sign": 4})
        # Vedha is Moon-based only, so it must be absent under an ascendant reference.
        for t in res["transits"]:
            self.assertIsNone(t["vedha"])

    def test_toggles_off(self):
        res = service.gochara_transits(NATAL, TRANSIT, use_vedha=False, use_ashtakavarga=False)
        for t in res["transits"]:
            self.assertIsNone(t["vedha"])
            self.assertIsNone(t["ashtakavarga"])

    def test_conventions_caveat_present(self):
        self.assertEqual(self.result["conventions"]["system"], "parashari_gochara")
        self.assertIn("pending", self.result["conventions"]["verification"].lower())

    def test_json_serializable(self):
        json.dumps(self.result)

    def test_does_not_mutate_charts(self):
        before = [(p.body_id, p.sidereal_longitude) for p in TRANSIT.planets]
        service.gochara_transits(NATAL, TRANSIT)
        after = [(p.body_id, p.sidereal_longitude) for p in TRANSIT.planets]
        self.assertEqual(before, after)


class TestGocharaHardFails(unittest.TestCase):
    def test_ashtakavarga_requires_complete_natal(self):
        # A natal chart missing a classical graha can't produce the BAV → hard-fail
        # (never fabricate). Drop Mercury from the natal chart.
        incomplete = replace(NATAL, planets=[p for p in NATAL.planets if p.body_id != "mercury"])
        with self.assertRaises(ValueError) as ctx:
            service.gochara_transits(incomplete, TRANSIT, use_ashtakavarga=True)
        self.assertIn("mercury", str(ctx.exception).lower())

    def test_incomplete_natal_ok_when_ashtakavarga_disabled(self):
        incomplete = replace(NATAL, planets=[p for p in NATAL.planets if p.body_id != "mercury"])
        res = service.gochara_transits(incomplete, TRANSIT, use_ashtakavarga=False)
        self.assertEqual(res["reference"]["kind"], "moon")

    def test_bad_reference_raises(self):
        with self.assertRaises(ValueError):
            service.gochara_transits(NATAL, TRANSIT, reference="sun")


if __name__ == "__main__":
    unittest.main()
