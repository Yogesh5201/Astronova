"""
Property/invariant tests for validate_structured_chart (offline).

A chart assembled by the builders is internally consistent, so it must PASS.
Each negative test then uses dataclasses.replace(...) to inject exactly one
defect and asserts the checker REJECTS the chart with ChartValidationError.
This guards the promises in the spec: never emit a chart that fails its own
invariants, and detect a silent ephemeris fallback.
"""
from __future__ import annotations

import os
import sys
import unittest
from dataclasses import replace

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.config import CalculationConfig
from astrova_ephemeris.invariants import validate_structured_chart
from astrova_ephemeris.errors import ChartValidationError

import _builders as B


class TestValidChartPasses(unittest.TestCase):
    def test_builder_chart_is_valid(self):
        cfg = CalculationConfig()
        chart = B.build_valid_chart(cfg)
        # Should not raise.
        validate_structured_chart(chart, cfg)

    def test_valid_across_several_ascendants(self):
        cfg = CalculationConfig()
        for asc in (5.0, 95.0, 185.0, 275.0, 359.5):
            for rahu in (10.0, 123.0, 300.0):
                chart = B.build_valid_chart(cfg, asc_lon=asc, rahu_lon=rahu)
                validate_structured_chart(chart, cfg)


class TestNegativeCases(unittest.TestCase):
    def setUp(self):
        self.cfg = CalculationConfig()
        self.chart = B.build_valid_chart(self.cfg)

    def _expect_reject(self, bad_chart):
        with self.assertRaises(ChartValidationError):
            validate_structured_chart(bad_chart, self.cfg)

    def test_longitude_out_of_range(self):
        bad_planet = replace(self.chart.planets[0], sidereal_longitude=400.0)
        self._expect_reject(replace(self.chart, planets=[bad_planet, *self.chart.planets[1:]]))

    def test_negative_longitude(self):
        bad_planet = replace(self.chart.planets[0], sidereal_longitude=-1.0)
        self._expect_reject(replace(self.chart, planets=[bad_planet, *self.chart.planets[1:]]))

    def test_sign_inconsistent_with_longitude(self):
        p = self.chart.planets[1]
        bad_sign = replace(p.sign, number=(p.sign.number % 12) + 1)  # wrong sign number
        bad_planet = replace(p, sign=bad_sign)
        self._expect_reject(replace(self.chart, planets=[self.chart.planets[0], bad_planet,
                                                         *self.chart.planets[2:]]))

    def test_pada_out_of_range(self):
        p = self.chart.planets[1]
        bad_planet = replace(p, nakshatra=replace(p.nakshatra, pada=5))
        self._expect_reject(replace(self.chart, planets=[self.chart.planets[0], bad_planet,
                                                         *self.chart.planets[2:]]))

    def test_rahu_ketu_not_opposite(self):
        # Rebuild ketu internally-consistent but NOT 180 deg from rahu.
        planets = list(self.chart.planets)
        for i, p in enumerate(planets):
            if p.body_id == "ketu":
                planets[i] = B.make_planet("ketu", "Ketu", 240.0, asc_lon=100.0)
        self._expect_reject(replace(self.chart, planets=planets))

    def test_house_count_wrong(self):
        self._expect_reject(replace(self.chart, houses=self.chart.houses[:11]))

    def test_house_numbers_not_unique(self):
        houses = list(self.chart.houses)
        houses[1] = replace(houses[1], house=1)  # duplicate house 1, missing 2
        self._expect_reject(replace(self.chart, houses=houses))

    def test_julian_day_crosscheck_mismatch(self):
        bad_meta = replace(self.chart.meta,
                           julian_day_crosscheck=self.chart.meta.julian_day_ut + 0.01)
        self._expect_reject(replace(self.chart, meta=bad_meta))

    def test_silent_ephemeris_fallback_detected(self):
        # config says swieph, but engine reported moshier -> must be rejected.
        bad_meta = replace(self.chart.meta, ephemeris_actually_used="moshier")
        self._expect_reject(replace(self.chart, meta=bad_meta))

    def test_ayanamsha_out_of_range(self):
        bad_meta = replace(self.chart.meta, ayanamsha_value_deg=55.0)
        self._expect_reject(replace(self.chart, meta=bad_meta))

    def test_ascendant_out_of_range(self):
        bad_asc = replace(self.chart.ascendant, sidereal_longitude=360.0)
        self._expect_reject(replace(self.chart, ascendant=bad_asc))


if __name__ == "__main__":
    unittest.main()
