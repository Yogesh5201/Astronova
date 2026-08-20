"""
Tests for graha drishti (planetary aspects) WIRED INTO the service layer (offline).

Like test_service_vargas.py, these do NOT need Swiss Ephemeris: they build a
valid StructuredChart with `_builders` (positions placed by real vedic_math),
then exercise `service.planetary_aspects` and its serialization. This pins the
integration point — chart positions -> whole-sign aspects -> JSON.
"""
from __future__ import annotations

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))  # for _builders when run directly

import _builders as b
from astrova_ephemeris import service
from astrova_ephemeris import aspects as A


class TestServiceAspects(unittest.TestCase):
    def setUp(self):
        # asc=100.0 (Cancer), sun=280 (Cap), moon=45 (Tau), mars=120 (Leo),
        # jupiter=200 (Lib), saturn=300 (Aqu), rahu=50 (Tau), ketu=230 (Sco).
        self.chart = b.build_valid_chart()

    def test_positions_are_sign_numbers_including_ascendant(self):
        out = service.planetary_aspects(self.chart)
        self.assertEqual(out["positions"]["ascendant"], 4)   # Cancer
        self.assertEqual(out["positions"]["moon"], 2)         # Taurus
        self.assertEqual(out["positions"]["saturn"], 11)      # Aquarius
        for p in self.chart.planets:
            self.assertIn(p.body_id, out["positions"])

    def test_expected_edges(self):
        edges = {(r["from"], r["to"], r["nth"]) for r in service.planetary_aspects(self.chart)["aspects"]}
        self.assertIn(("sun", "ascendant", 7), edges)   # Sun aspects the Lagna
        self.assertIn(("mars", "saturn", 7), edges)
        self.assertIn(("saturn", "mars", 7), edges)
        self.assertIn(("jupiter", "saturn", 5), edges)
        self.assertIn(("saturn", "ketu", 10), edges)

    def test_ascendant_casts_nothing(self):
        out = service.planetary_aspects(self.chart)
        self.assertNotIn("ascendant", out["signs_aspected"])
        self.assertNotIn("ascendant", out["houses_aspected"])
        for r in out["aspects"]:
            self.assertNotEqual(r["from"], "ascendant")

    def test_houses_aspected_relative_to_lagna(self):
        # Saturn in Aquarius (8th from Cancer Lagna) -> aspects 10th/2nd/5th houses.
        out = service.planetary_aspects(self.chart)
        self.assertEqual(out["houses_aspected"]["saturn"], [2, 5, 10])
        # Sun in Capricorn sits in the 7th house; its 7th aspect lands back on the
        # 1st house (the Lagna) — consistent with the sun->ascendant edge above.
        self.assertEqual(out["houses_aspected"]["sun"], [1])

    def test_signs_aspected_are_sign_numbers(self):
        out = service.planetary_aspects(self.chart)
        # Mars in Leo aspects Scorpio(8), Aquarius(11), Pisces(12) as sign numbers.
        self.assertEqual(out["signs_aspected"]["mars"], [8, 11, 12])

    def test_default_node_convention_is_seventh_only(self):
        out = service.planetary_aspects(self.chart)
        self.assertEqual(out["conventions"]["nodes"]["convention"], "seventh_only")

    def test_node_convention_parameter(self):
        wide = service.planetary_aspects(self.chart, node_aspects="five_seven_nine")
        edges = {(r["from"], r["to"], r["nth"]) for r in wide["aspects"]}
        # Rahu in Taurus with 5/7/9 additionally aspects Capricorn (9th) -> the Sun.
        self.assertIn(("rahu", "sun", 9), edges)
        self.assertEqual(wide["conventions"]["nodes"]["aspects_nth"], [5, 7, 9])

    def test_result_is_json_serializable(self):
        out = service.planetary_aspects(self.chart)
        restored = json.loads(json.dumps(out))
        self.assertEqual(restored["conventions"]["system"], "parashari_graha_drishti")
        self.assertIn("aspects", restored)

    def test_unknown_node_convention_raises(self):
        with self.assertRaises(KeyError):
            service.planetary_aspects(self.chart, node_aspects="made_up")

    def test_does_not_mutate_chart(self):
        service.planetary_aspects(self.chart)
        self.assertIsNone(self.chart.dashas)  # unrelated field untouched


if __name__ == "__main__":
    unittest.main()
