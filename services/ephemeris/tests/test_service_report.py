"""
Integration tests for service.full_report — the deterministic capstone that
composes every applicable engine over one chart.

Offline: builds complete/partial StructuredCharts with the shared test builders
(no Swiss Ephemeris) and checks the composition wiring, the honest
degrade-don't-abort behavior for partial charts, the aggregated verification
block, section selection, the gochara/transit path, and JSON-serializability.
"""
from __future__ import annotations

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))  # for _builders / sibling helpers

from astrova_ephemeris import service
from astrova_ephemeris import report
# Reuse the shadbala integration builder (complete chart WITH a valid birth dict,
# which Shadbala's Kala bala requires).
from test_service_shadbala import make_full_chart, _BIRTH

# A complete natal chart: all seven classical grahas + nodes, valid birth time.
FULL = make_full_chart(100.0, {
    "sun": 280.0, "moon": 45.0, "mars": 120.0, "mercury": 268.0,
    "jupiter": 200.0, "venus": 310.0, "saturn": (300.0, -0.08),
    "rahu": 50.0, "ketu": 230.0,
})

# A partial chart missing mercury + venus (trips Ashtakavarga's hard-fail).
PARTIAL = make_full_chart(100.0, {
    "sun": 280.0, "moon": 45.0, "mars": 120.0, "jupiter": 200.0,
    "saturn": 300.0, "rahu": 50.0, "ketu": 230.0,
})

NATAL_SECTIONS = ("vargas", "aspects", "dignities", "ashtakavarga",
                  "shadbala", "yogas")


class TestFullReportComplete(unittest.TestCase):
    def setUp(self):
        self.rep = service.full_report(FULL)

    def test_top_level_shape(self):
        for key in ("report_version", "conventions", "chart", "sections",
                    "highlights", "verification"):
            self.assertIn(key, self.rep)

    def test_report_version_matches_module(self):
        self.assertEqual(self.rep["report_version"], report.REPORT_VERSION)

    def test_chart_is_the_serialized_chart(self):
        # The embedded chart is exactly StructuredChart.to_dict() (no new data).
        self.assertEqual(self.rep["chart"], FULL.to_dict())

    def test_all_natal_sections_available(self):
        for key in NATAL_SECTIONS:
            self.assertIn("conventions", self.rep["sections"][key],
                          msg=f"{key} should be available for a complete chart")

    def test_gochara_unavailable_without_transit(self):
        g = self.rep["sections"]["gochara"]
        self.assertFalse(g.get("available", True))
        self.assertIn("transit_chart", g["reason"])

    def test_every_available_natal_section_is_flagged_pending(self):
        # Current project state: every derived layer carries flagged conventions
        # pending independent cross-check. The composite must surface all of them.
        pending = self.rep["verification"]["pending_stage1_crosscheck"]
        self.assertEqual(set(pending), set(NATAL_SECTIONS))

    def test_verification_excludes_unavailable_sections(self):
        # gochara produced no conventions, so it is absent from per_section.
        sects = {e["section"] for e in self.rep["verification"]["per_section"]}
        self.assertEqual(sects, set(NATAL_SECTIONS))

    def test_deferred_items_are_flattened_with_section(self):
        deferred = self.rep["verification"]["deferred"]
        # yogas defers Raja/Dhana/Neecha-Bhanga/Sade-Sati etc.
        self.assertTrue(deferred)
        for d in deferred:
            self.assertIn("section", d)
            self.assertIn("name", d)

    def test_highlights_are_factual_strings(self):
        hi = self.rep["highlights"]
        self.assertTrue(hi)
        self.assertTrue(all(isinstance(h, str) for h in hi))
        joined = "\n".join(hi)
        self.assertIn("Lagna", joined)
        self.assertIn("Moon:", joined)

    def test_json_serializable(self):
        # The whole report must round-trip as JSON (the AI-layer contract).
        s = json.dumps(self.rep)
        self.assertEqual(json.loads(s)["report_version"], report.REPORT_VERSION)


class TestFullReportPartialDegrades(unittest.TestCase):
    def setUp(self):
        self.rep = service.full_report(PARTIAL)

    def test_ashtakavarga_degrades_not_raises(self):
        av = self.rep["sections"]["ashtakavarga"]
        self.assertFalse(av.get("available", True))
        self.assertIn("mercury", av["reason"])
        self.assertIn("venus", av["reason"])

    def test_other_sections_still_build(self):
        # A single section's hard-fail must not abort the rest of the report.
        for key in ("vargas", "aspects", "dignities", "shadbala", "yogas"):
            self.assertIn("conventions", self.rep["sections"][key],
                          msg=f"{key} should still build on the partial chart")

    def test_degraded_section_excluded_from_pending(self):
        pending = self.rep["verification"]["pending_stage1_crosscheck"]
        self.assertNotIn("ashtakavarga", pending)

    def test_report_still_json_serializable(self):
        json.dumps(self.rep)


class TestMissingBirthTimeDegrades(unittest.TestCase):
    def test_shadbala_degrades_when_birth_time_missing(self):
        # Shadbala reads birth clock/date fields; an empty birth dict makes it
        # raise KeyError, which full_report must convert into a graceful skip.
        chart = make_full_chart(100.0, {
            "sun": 280.0, "moon": 45.0, "mars": 120.0, "mercury": 268.0,
            "jupiter": 200.0, "venus": 310.0, "saturn": 300.0}, birth={})
        rep = service.full_report(chart)
        sb = rep["sections"]["shadbala"]
        self.assertFalse(sb.get("available", True))
        self.assertIn("missing required field", sb["reason"])
        # ...but the rest of the report is intact.
        self.assertIn("conventions", rep["sections"]["yogas"])


class TestSectionSelection(unittest.TestCase):
    def test_include_subset_only_builds_those(self):
        rep = service.full_report(FULL, include=["vargas", "yogas"])
        self.assertEqual(set(rep["sections"]), {"vargas", "yogas"})

    def test_include_is_case_insensitive(self):
        rep = service.full_report(FULL, include=["VARGAS"])
        self.assertIn("vargas", rep["sections"])

    def test_unknown_section_raises_value_error(self):
        with self.assertRaises(ValueError):
            service.full_report(FULL, include=["astrology"])

    def test_vargas_subset_passed_through(self):
        rep = service.full_report(FULL, include=["vargas"], vargas=["D1", "D9"])
        self.assertEqual(set(rep["sections"]["vargas"]["charts"]), {"D1", "D9"})


class TestGocharaPath(unittest.TestCase):
    def test_gochara_available_with_transit(self):
        rep = service.full_report(FULL, transit_chart=FULL)
        self.assertIn("conventions", rep["sections"]["gochara"])
        self.assertIn("gochara",
                      rep["verification"]["pending_stage1_crosscheck"])

    def test_gochara_reference_ascendant(self):
        rep = service.full_report(FULL, transit_chart=FULL,
                                  gochara_reference="ascendant")
        self.assertEqual(rep["sections"]["gochara"]["reference"]["kind"],
                         "ascendant")

    def test_include_gochara_without_transit_is_unavailable(self):
        rep = service.full_report(FULL, include=["gochara"])
        self.assertFalse(rep["sections"]["gochara"].get("available", True))


if __name__ == "__main__":
    unittest.main()
