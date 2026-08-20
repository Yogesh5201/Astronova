"""
Integration tests for service.ashtakavarga_charts — the opt-in Ashtakavarga
entry point. Offline: builds StructuredCharts with the test builders (no Swiss
Ephemeris) and checks the wiring, the classical invariants, JSON-serializability,
and the hard-fail-on-incomplete-chart behavior.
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
from astrova_ephemeris import ashtakavarga as av
from astrova_ephemeris import vedic_math as vm
from _builders import build_valid_chart, make_planet


def full_chart():
    """build_valid_chart lacks Mercury and Venus; add them so all seven classical
    grahas (and thus all eight Ashtakavarga contributors) are present."""
    chart = build_valid_chart()
    asc_lon = chart.ascendant.sidereal_longitude
    mercury = make_planet("mercury", "Mercury", 268.0, asc_lon=asc_lon)  # Sagittarius
    venus = make_planet("venus", "Venus", 310.0, asc_lon=asc_lon)        # Aquarius
    return replace(chart, planets=list(chart.planets) + [mercury, venus])


class TestAshtakavargaService(unittest.TestCase):
    def setUp(self):
        self.chart = full_chart()
        self.result = service.ashtakavarga_charts(self.chart)

    def test_positions_are_eight_contributors_with_sign_numbers(self):
        positions = self.result["positions"]
        self.assertEqual(set(positions), set(av.CONTRIBUTORS))
        self.assertIn("ascendant", positions)
        self.assertTrue(all(1 <= n <= 12 for n in positions.values()))
        # spot-check against the known builder longitudes
        self.assertEqual(positions["sun"], vm.sign_index(280.0) + 1)       # Capricorn = 10
        self.assertEqual(positions["ascendant"], vm.sign_index(100.0) + 1) # Cancer = 4
        self.assertEqual(positions["mercury"], vm.sign_index(268.0) + 1)   # Sagittarius = 9
        self.assertEqual(positions["venus"], vm.sign_index(310.0) + 1)     # Aquarius = 11

    def test_nodes_are_not_contributors(self):
        self.assertNotIn("rahu", self.result["positions"])
        self.assertNotIn("ketu", self.result["positions"])
        self.assertNotIn("rahu", self.result["bhinna"])
        self.assertNotIn("ketu", self.result["bhinna"])

    def test_bhinna_has_seven_grahas_with_classical_totals(self):
        bhinna = self.result["bhinna"]
        self.assertEqual(set(bhinna), set(av.CLASSICAL_GRAHAS))
        for p in av.CLASSICAL_GRAHAS:
            self.assertEqual(len(bhinna[p]["bindus"]), 12, p)
            self.assertTrue(all(0 <= v <= 8 for v in bhinna[p]["bindus"]), p)
            self.assertEqual(bhinna[p]["total"], sum(bhinna[p]["bindus"]), p)
            self.assertEqual(bhinna[p]["total"], av.BAV_TOTALS[p], p)

    def test_sarva_totals_337_and_is_sum_of_bhinna(self):
        sarva = self.result["sarva"]
        self.assertEqual(len(sarva["bindus"]), 12)
        self.assertEqual(sarva["total"], 337)
        expected = [
            sum(self.result["bhinna"][p]["bindus"][k] for p in av.CLASSICAL_GRAHAS)
            for k in range(12)
        ]
        self.assertEqual(sarva["bindus"], expected)

    def test_matches_pure_engine_directly(self):
        # Re-derive the contributor sign map the same way and compare, proving the
        # service uses sign_index and array orientation correctly.
        sign_by_contributor = {"ascendant": vm.sign_index(100.0)}
        sign_by_contributor.update({
            p.body_id: vm.sign_index(p.sidereal_longitude)
            for p in self.chart.planets if p.body_id in av.CLASSICAL_GRAHAS
        })
        for p in av.CLASSICAL_GRAHAS:
            self.assertEqual(
                self.result["bhinna"][p]["bindus"],
                list(av.bhinnashtakavarga(p, sign_by_contributor)),
                p,
            )
        self.assertEqual(
            self.result["sarva"]["bindus"],
            list(av.sarvashtakavarga(sign_by_contributor)),
        )

    def test_conventions_caveat_present(self):
        conv = self.result["conventions"]
        self.assertEqual(conv["system"], "parashari_ashtakavarga")
        self.assertEqual(conv["sav_total"], 337)
        self.assertIn("pending", conv["verification"].lower())

    def test_json_serializable(self):
        json.dumps(self.result)  # must not raise

    def test_does_not_mutate_chart(self):
        before = [(p.body_id, p.sidereal_longitude) for p in self.chart.planets]
        service.ashtakavarga_charts(self.chart)
        after = [(p.body_id, p.sidereal_longitude) for p in self.chart.planets]
        self.assertEqual(before, after)


class TestHardFailOnIncompleteChart(unittest.TestCase):
    def test_missing_classical_grahas_raise(self):
        # The default builder lacks Mercury and Venus — Ashtakavarga is undefined
        # and must hard-fail rather than fabricate the missing positions.
        chart = build_valid_chart()
        with self.assertRaises(ValueError) as ctx:
            service.ashtakavarga_charts(chart)
        msg = str(ctx.exception).lower()
        self.assertIn("mercury", msg)
        self.assertIn("venus", msg)
        self.assertIn("fabricate", msg)


if __name__ == "__main__":
    unittest.main()
