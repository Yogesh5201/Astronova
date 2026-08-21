"""
Combustion (Asta) WIRED INTO the service layer (offline, no Swiss Ephemeris).

Like test_service_dignities.py, this builds a valid StructuredChart with
`_builders` (positions placed by real vedic_math) and exercises the combustion
block that rides inside `service.planetary_dignities`. The builder chart has no
Mercury/Venus, so a custom planet list adds a combust Mercury (3 deg from the
Sun) and a RETROGRADE Venus (9 deg — combust if direct, but not once the
retrograde orb tightens to 8) to pin the integration end to end: chart positions
-> combustion states -> JSON. The Sun (reference) and the nodes must be
EXCLUDED, never given a fabricated state.
"""
from __future__ import annotations

import dataclasses
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))  # for _builders when run directly

import _builders as b
from astrova_ephemeris import service
from astrova_ephemeris import combustion as c

SUN_LON = 280.0  # the builder places the Sun at 280 (Capricorn)


def chart_with_inner_planets():
    """Builder chart + a combust Mercury (direct, 3 deg) and a retrograde Venus (9 deg)."""
    base = b.build_valid_chart()
    planets = list(base.planets)
    planets.append(b.make_planet("mercury", "Mercury", SUN_LON + 3.0, asc_lon=100.0))
    planets.append(b.make_planet("venus", "Venus", SUN_LON + 9.0, asc_lon=100.0, speed=-0.5))
    return dataclasses.replace(base, planets=planets)


class TestServiceCombustion(unittest.TestCase):
    def setUp(self):
        self.chart = chart_with_inner_planets()
        self.out = service.planetary_dignities(self.chart)
        self.comb = self.out["combustion"]

    def test_combustion_block_present_in_dignities(self):
        self.assertIn("combustion", self.out)
        self.assertEqual(self.comb["reference"], "sun")

    def test_states_cover_exactly_the_six_combustible_grahas(self):
        self.assertEqual(set(self.comb["states"]), set(c.COMBUSTIBLE))
        self.assertNotIn("sun", self.comb["states"])
        self.assertNotIn("rahu", self.comb["states"])
        self.assertNotIn("ketu", self.comb["states"])

    def test_sun_and_nodes_excluded_with_reason(self):
        self.assertEqual(self.comb["excluded"]["bodies"], ["ketu", "rahu", "sun"])
        reason = self.comb["excluded"]["reason"].lower()
        self.assertIn("reference", reason)
        self.assertIn("shadow", reason)

    def test_mercury_is_combust(self):
        merc = self.comb["states"]["mercury"]
        self.assertEqual(merc["separation"], 3.0)
        self.assertEqual(merc["orb"], 14.0)
        self.assertTrue(merc["combust"])
        self.assertFalse(merc["retrograde_orb_applied"])

    def test_retrograde_venus_uses_tightened_orb_and_is_not_combust(self):
        ven = self.comb["states"]["venus"]
        self.assertEqual(ven["separation"], 9.0)
        self.assertTrue(ven["retrograde"])
        self.assertTrue(ven["retrograde_orb_applied"])
        self.assertEqual(ven["orb"], 8.0)          # tightened from 10
        self.assertFalse(ven["combust"])           # 9 > 8

    def test_distant_grahas_not_combust(self):
        # saturn 300 (20 deg), jupiter 200 (80 deg), mars 120 (160 deg), moon 45 (125 deg).
        for p in ("saturn", "jupiter", "mars", "moon"):
            self.assertFalse(self.comb["states"][p]["combust"], p)

    def test_conventions_carried_with_block(self):
        self.assertEqual(self.comb["conventions"]["system"], "parashari_combustion_asta")
        self.assertEqual(self.comb["conventions"]["cazimi"]["convention"], "out_of_scope")

    def test_output_is_json_serializable(self):
        self.assertTrue(json.dumps(self.out))

    def test_no_chart_mutation(self):
        before = service.chart_to_json(self.chart)
        service.planetary_dignities(self.chart)
        self.assertEqual(before, service.chart_to_json(self.chart))

    def test_combustion_is_additive_dignities_still_intact(self):
        # The block rides inside dignities without disturbing the existing payload.
        for key in ("dignities", "compound_relationships", "excluded", "conventions"):
            self.assertIn(key, self.out)
        self.assertEqual(self.out["dignities"]["moon"]["dignity"], "exalted")


class TestServiceCombustionDegrades(unittest.TestCase):
    def test_absent_sun_degrades_honestly(self):
        chart = chart_with_inner_planets()
        no_sun = dataclasses.replace(
            chart, planets=[p for p in chart.planets if p.body_id != "sun"]
        )
        block = service.planetary_dignities(no_sun)["combustion"]
        self.assertFalse(block["available"])
        self.assertIn("Sun", block["reason"])
        self.assertNotIn("states", block)   # nothing fabricated without the reference

    def test_builder_chart_without_inner_planets_still_produces_block(self):
        # No Mercury/Venus at all: states simply omit them, never invent them.
        out = service.planetary_dignities(b.build_valid_chart())
        states = out["combustion"]["states"]
        self.assertEqual(set(states), {"moon", "mars", "jupiter", "saturn"})
        self.assertNotIn("mercury", states)
        self.assertNotIn("venus", states)


if __name__ == "__main__":
    unittest.main(verbosity=2)
