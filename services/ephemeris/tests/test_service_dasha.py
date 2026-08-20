"""
Tests for the dasha timeline WIRED INTO the chart pipeline (offline).

These do NOT need Swiss Ephemeris: they use the `_builders` helper to construct
a valid StructuredChart (whose Moon is placed by real vedic_math), then exercise
`service._vimshottari_timeline` and the serialization path. This pins the
integration point — chart -> attached dasha timeline -> JSON — so it stays green.
"""
from __future__ import annotations

import json
import os
import sys
import unittest
from dataclasses import replace
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))  # for _builders when run directly

import _builders as b
from astrova_ephemeris import service, dasha
from astrova_ephemeris import vedic_math as vm

UTC = datetime(1990, 1, 1, 6, 30, tzinfo=timezone.utc)


class TestSerializationIsListBased(unittest.TestCase):
    """to_dict() must emit JSON-style lists, not tuples, for sub_periods."""

    def test_leaf_sub_periods_is_empty_list(self):
        tree = dasha.build_vimshottari(UTC, 45.0, levels=2)
        d = tree[0].to_dict()
        self.assertIsInstance(d["sub_periods"], list)
        self.assertEqual(d["sub_periods"][0]["sub_periods"], [])  # list, not ()

    def test_period_to_dict_is_json_serializable(self):
        tree = dasha.build_vimshottari(UTC, 45.0, levels=3)
        # round-trips without raising (would raise if a tuple/dataclass leaked)
        payload = [p.to_dict() for p in tree]
        restored = json.loads(json.dumps(payload))
        self.assertEqual(len(restored), 9)
        self.assertEqual(restored[0]["level"], 1)
        self.assertIsInstance(restored[0]["sub_periods"], list)

    def test_active_to_dict_drops_sub_periods_and_keeps_remaining(self):
        tree = dasha.build_vimshottari(UTC, 45.0, levels=3)
        a = dasha.find_active(tree, UTC).to_dict()
        self.assertNotIn("sub_periods", a["maha"])
        self.assertGreaterEqual(a["remaining_days_maha"], 0.0)
        json.dumps(a)  # must be serializable


class TestServiceWiring(unittest.TestCase):
    def setUp(self):
        self.chart = b.build_valid_chart()  # 'moon' planet at 45.0 deg (Rohini)

    def test_timeline_built_from_moon_longitude(self):
        tl = service._vimshottari_timeline(self.chart, UTC, levels=2)
        self.assertIsNotNone(tl)
        self.assertEqual(tl["moon_longitude"], 45.0)
        self.assertEqual(len(tl["mahadashas"]), 9)
        # starting lord matches the Moon's nakshatra lord (Rohini -> Moon)
        self.assertEqual(tl["mahadashas"][0]["lord"], vm.nakshatra(45.0)["lord"])

    def test_levels_control_depth(self):
        one = service._vimshottari_timeline(self.chart, UTC, levels=1)
        self.assertEqual(one["mahadashas"][0]["sub_periods"], [])
        three = service._vimshottari_timeline(self.chart, UTC, levels=3)
        self.assertEqual(
            len(three["mahadashas"][0]["sub_periods"][0]["sub_periods"]), 9)

    def test_conventions_travel_with_timeline(self):
        tl = service._vimshottari_timeline(self.chart, UTC, levels=1)
        self.assertEqual(tl["conventions"]["system"], "vimshottari")
        self.assertEqual(tl["conventions"]["year_days"], dasha.DASHA_YEAR_DAYS)

    def test_full_chart_json_includes_dashas_summing_to_120(self):
        tl = service._vimshottari_timeline(self.chart, UTC, levels=2)
        full = replace(self.chart, dashas=tl)
        d = json.loads(service.chart_to_json(full))
        self.assertIn("dashas", d)
        total = sum(m["duration_years"] for m in d["dashas"]["mahadashas"])
        self.assertAlmostEqual(total, 120.0, places=6)

    def test_missing_moon_yields_none_never_fabricated(self):
        no_moon = replace(
            self.chart, planets=[p for p in self.chart.planets if p.body_id != "moon"])
        self.assertIsNone(service._vimshottari_timeline(no_moon, UTC, levels=2))

    def test_bare_chart_has_no_dashas_by_default(self):
        # StructuredChart.dashas defaults to None so a positional-only chart is valid
        self.assertIsNone(self.chart.dashas)


if __name__ == "__main__":
    unittest.main()
