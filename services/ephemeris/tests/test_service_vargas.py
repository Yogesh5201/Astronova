"""
Tests for the divisional-chart (varga) mapping WIRED INTO the service layer
(offline).

Like test_service_dasha.py, these do NOT need Swiss Ephemeris: they build a
valid StructuredChart with `_builders` (positions placed by real vedic_math),
then exercise `service.divisional_charts` and its serialization. This pins the
integration point — chart positions -> varga signs -> JSON — so it stays green.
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
from astrova_ephemeris import vargas as vg
from astrova_ephemeris import vedic_math as vm


class TestServiceVargas(unittest.TestCase):
    def setUp(self):
        # asc=100.0 (Cancer), moon=45.0 (Taurus), mars=120.0 (Leo), etc.
        self.chart = b.build_valid_chart()

    def test_default_returns_full_shodasavarga(self):
        out = service.divisional_charts(self.chart)
        self.assertEqual(set(out["charts"].keys()), set(vg.SHODASAVARGA))

    def test_subset_keys_are_honored_and_uppercased(self):
        out = service.divisional_charts(self.chart, keys=["d1", "d9"])
        self.assertEqual(set(out["charts"].keys()), {"D1", "D9"})

    def test_positions_include_ascendant_and_all_planets(self):
        out = service.divisional_charts(self.chart, keys=["D1"])
        self.assertEqual(out["positions"]["ascendant"], 100.0)
        self.assertEqual(out["positions"]["moon"], 45.0)
        # every planet in the chart appears
        for p in self.chart.planets:
            self.assertIn(p.body_id, out["positions"])

    def test_d1_reproduces_natal_signs(self):
        # D1 (Rashi) of every body must equal that body's own natal sign.
        out = service.divisional_charts(self.chart, keys=["D1"])
        d1 = out["charts"]["D1"]
        self.assertEqual(d1["ascendant"]["name"], self.chart.ascendant.sign.name)
        by_id = {p.body_id: p for p in self.chart.planets}
        for bid, placement in d1.items():
            if bid == "ascendant":
                continue
            self.assertEqual(placement["name"], by_id[bid].sign.name, bid)

    def test_moon_navamsa_matches_engine(self):
        # Moon at 45.0 -> D9 must match the standalone varga engine.
        out = service.divisional_charts(self.chart, keys=["D9"])
        expected = vg.sign_info(vg.divisional_sign_index(45.0, "D9"))
        self.assertEqual(out["charts"]["D9"]["moon"], expected)

    def test_conventions_carry_verification_caveat(self):
        out = service.divisional_charts(self.chart, keys=["D1"])
        self.assertEqual(out["conventions"]["system"], "shodasavarga")
        self.assertIn("cross-check", out["conventions"]["verification"])

    def test_result_is_json_serializable(self):
        out = service.divisional_charts(self.chart)
        restored = json.loads(json.dumps(out))
        self.assertEqual(len(restored["charts"]), 16)
        self.assertIn("ascendant", restored["positions"])

    def test_unknown_varga_key_raises(self):
        with self.assertRaises(KeyError):
            service.divisional_charts(self.chart, keys=["D1", "D99"])

    def test_does_not_mutate_or_attach_to_chart(self):
        # divisional_charts is a pure read; the chart must be untouched.
        service.divisional_charts(self.chart)
        self.assertIsNone(self.chart.dashas)  # unrelated field still default


if __name__ == "__main__":
    unittest.main()
