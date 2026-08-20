"""
Pure unit tests for astrova_ephemeris.report — the composite-report composer.

Offline and dependency-free: exercises conventions(), section_integrity(),
aggregate_verification(), build_highlights(), and the import-time asserts using
synthetic convention/chart dicts. No Swiss Ephemeris, no service layer.

The point of most of these tests is INTEGRITY, not formatting: the composite
must never launder a flagged section into looking settled, must flatten every
deferred item, and must degrade (not raise) on partial charts.
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import report


class TestModuleInvariants(unittest.TestCase):
    def test_report_version_is_positive_int(self):
        self.assertIsInstance(report.REPORT_VERSION, int)
        self.assertGreaterEqual(report.REPORT_VERSION, 1)

    def test_derived_sections_non_empty_and_unique(self):
        self.assertTrue(report.DERIVED_SECTIONS)
        self.assertEqual(len(set(report.DERIVED_SECTIONS)),
                         len(report.DERIVED_SECTIONS))

    def test_gochara_is_last(self):
        # gochara needs a transit chart, so it is intentionally ordered last.
        self.assertEqual(report.DERIVED_SECTIONS[-1], "gochara")

    def test_expected_section_set(self):
        self.assertEqual(
            set(report.DERIVED_SECTIONS),
            {"vargas", "aspects", "dignities", "ashtakavarga",
             "shadbala", "yogas", "gochara"})


class TestConventions(unittest.TestCase):
    def setUp(self):
        self.conv = report.conventions()

    def test_shape(self):
        for key in ("system", "report_version", "scope", "sections",
                    "verification"):
            self.assertIn(key, self.conv)

    def test_system_name(self):
        self.assertEqual(self.conv["system"], "astrova_composite_report")

    def test_sections_match_derived(self):
        self.assertEqual(self.conv["sections"], list(report.DERIVED_SECTIONS))

    def test_report_version_matches_constant(self):
        self.assertEqual(self.conv["report_version"], report.REPORT_VERSION)

    def test_scope_disclaims_new_data_and_interpretation(self):
        scope = self.conv["scope"].lower()
        self.assertIn("no astronomical", scope)
        self.assertIn("no interpretation", scope)
        self.assertIn("composition", scope)

    def test_verification_names_the_swiss_pipeline_and_degrade_contract(self):
        v = self.conv["verification"].lower()
        self.assertIn("swiss ephemeris", v)
        self.assertIn("never fabricated", v)


class TestSectionIntegrity(unittest.TestCase):
    def test_stage1_phrase_flags_pending(self):
        conv = {"system": "x",
                "verification": "documented rules pending stage-1 cross-check"}
        self.assertTrue(
            report.section_integrity("s", conv)["pending_stage1_crosscheck"])

    def test_expert_confirmation_phrase_flags_pending(self):
        # aspects/dignities use this phrasing, NOT "stage-1".
        conv = {"system": "x",
                "verification": "the nodal convention requires expert "
                                "confirmation before production trust"}
        self.assertTrue(
            report.section_integrity("s", conv)["pending_stage1_crosscheck"])

    def test_each_marker_phrase_is_detected(self):
        for phrase in ("stage-1", "expert confirmation", "expert review",
                       "before production trust", "requires expert", "pending"):
            conv = {"system": "x", "verification": f"note: {phrase} applies"}
            self.assertTrue(
                report.section_integrity("s", conv)["pending_stage1_crosscheck"],
                msg=f"marker not detected: {phrase!r}")

    def test_marker_detection_is_case_insensitive(self):
        conv = {"system": "x",
                "verification": "REQUIRES EXPERT CONFIRMATION Before Production Trust"}
        self.assertTrue(
            report.section_integrity("s", conv)["pending_stage1_crosscheck"])

    def test_settled_verification_is_not_pending(self):
        conv = {"system": "x",
                "verification": "undisputed classical values asserted at import"}
        self.assertFalse(
            report.section_integrity("s", conv)["pending_stage1_crosscheck"])

    def test_nonempty_convention_flagged_forces_pending(self):
        # Even if the prose has no marker, a flagged convention means pending.
        conv = {"system": "x", "verification": "all good",
                "convention_flagged": [{"item": "sub-bala approximation"}]}
        self.assertTrue(
            report.section_integrity("s", conv)["pending_stage1_crosscheck"])

    def test_empty_convention_flagged_is_not_pending(self):
        conv = {"system": "x", "verification": "settled",
                "convention_flagged": []}
        self.assertFalse(
            report.section_integrity("s", conv)["pending_stage1_crosscheck"])

    def test_non_dict_conv_is_safe(self):
        entry = report.section_integrity("s", None)
        self.assertEqual(entry["section"], "s")
        self.assertIsNone(entry["system"])
        self.assertFalse(entry["pending_stage1_crosscheck"])

    def test_missing_verification_key_is_not_pending(self):
        entry = report.section_integrity("s", {"system": "x"})
        self.assertFalse(entry["pending_stage1_crosscheck"])
        self.assertNotIn("verification", entry)

    def test_passes_through_structured_fields(self):
        conv = {"system": "x", "verification": "stage-1",
                "undisputed_asserted": ["a"], "convention_flagged": ["b"],
                "deferred": [{"name": "Raja yoga"}]}
        entry = report.section_integrity("s", conv)
        self.assertEqual(entry["undisputed_asserted"], ["a"])
        self.assertEqual(entry["convention_flagged"], ["b"])
        self.assertEqual(entry["deferred"], [{"name": "Raja yoga"}])
        self.assertEqual(entry["verification"], "stage-1")


class TestAggregateVerification(unittest.TestCase):
    def test_empty_input(self):
        agg = report.aggregate_verification({})
        self.assertEqual(agg["pending_stage1_crosscheck"], [])
        self.assertEqual(agg["deferred"], [])
        self.assertEqual(agg["per_section"], [])
        self.assertIn("note", agg)

    def test_pending_list_is_sorted_and_only_flagged(self):
        section_conv = {
            "yogas": {"system": "y", "verification": "stage-1"},
            "aspects": {"system": "a",
                        "verification": "requires expert confirmation"},
            "settled": {"system": "s", "verification": "undisputed"},
        }
        agg = report.aggregate_verification(section_conv)
        self.assertEqual(agg["pending_stage1_crosscheck"], ["aspects", "yogas"])

    def test_deferred_flattening_with_and_without_reason(self):
        section_conv = {
            "yogas": {"system": "y", "verification": "stage-1",
                      "deferred": [{"name": "Raja", "reason": "needs rules"},
                                   {"name": "Neecha-Bhanga"}]},
        }
        agg = report.aggregate_verification(section_conv)
        self.assertEqual(agg["deferred"], [
            {"section": "yogas", "name": "Raja", "reason": "needs rules"},
            {"section": "yogas", "name": "Neecha-Bhanga", "reason": None},
        ])

    def test_deferred_handles_non_dict_entries(self):
        section_conv = {"s": {"system": "s", "verification": "stage-1",
                              "deferred": ["PlainString"]}}
        agg = report.aggregate_verification(section_conv)
        self.assertEqual(agg["deferred"],
                         [{"section": "s", "name": "PlainString", "reason": None}])

    def test_per_section_length_matches_input(self):
        section_conv = {"a": {"system": "a", "verification": "stage-1"},
                        "b": {"system": "b", "verification": "settled"}}
        agg = report.aggregate_verification(section_conv)
        self.assertEqual(len(agg["per_section"]), 2)

    def test_note_mentions_no_new_claims(self):
        agg = report.aggregate_verification({})
        self.assertIn("no new astronomical claims", agg["note"].lower())


class TestBuildHighlights(unittest.TestCase):
    def _full_chart(self):
        return {
            "ascendant": {"sign": {"name": "Aries"}},
            "planets": [
                {"body_id": "sun", "sign": {"name": "Aquarius"}},
                {"body_id": "moon", "sign": {"name": "Taurus"},
                 "nakshatra": {"name": "Rohini", "pada": 2}},
            ],
            "dashas": {"mahadashas": [
                {"lord": "ketu", "start_iso": "1989-05-01T00:00:00Z"}]},
        }

    def _full_sections(self):
        return {
            "shadbala": {"ranking": [{"planet": "saturn", "total_rupas": 7.34}]},
            "yogas": {"summary": {"yogas_present": ["Ruchaka"],
                                  "doshas_present": ["Kemadruma"]}},
        }

    def test_full_data_produces_all_lines(self):
        hi = report.build_highlights(self._full_chart(), self._full_sections())
        joined = "\n".join(hi)
        self.assertIn("Lagna (Ascendant): Aries", joined)
        self.assertIn("Moon: Taurus, Rohini nakshatra pada 2", joined)
        self.assertIn("Sun: Aquarius", joined)
        self.assertIn("Birth Mahadasha: Ketu", joined)
        self.assertIn("Saturn", joined)
        self.assertIn("Yogas present: Ruchaka", joined)
        self.assertIn("Doshas present: Kemadruma", joined)

    def test_empty_chart_and_sections_no_error(self):
        self.assertEqual(report.build_highlights({}, {}), [])

    def test_none_planets_and_ascendant(self):
        hi = report.build_highlights(
            {"planets": None, "ascendant": None}, {"shadbala": {"ranking": []}})
        self.assertEqual(hi, [])

    def test_moon_sign_only_no_nakshatra(self):
        chart = {"planets": [{"body_id": "moon", "sign": {"name": "Leo"}}]}
        hi = report.build_highlights(chart, {})
        self.assertIn("Moon: Leo", "\n".join(hi))

    def test_moon_nakshatra_without_pada(self):
        chart = {"planets": [
            {"body_id": "moon", "sign": {"name": "Leo"},
             "nakshatra": {"name": "Magha"}}]}
        hi = report.build_highlights(chart, {})
        line = next(h for h in hi if h.startswith("Moon:"))
        self.assertIn("Magha nakshatra", line)
        self.assertNotIn("pada", line)

    def test_empty_yogas_and_doshas_say_none_detected(self):
        sections = {"yogas": {"summary": {"yogas_present": [],
                                          "doshas_present": []}}}
        hi = report.build_highlights({}, sections)
        joined = "\n".join(hi)
        self.assertIn("Yogas present: none detected", joined)
        self.assertIn("Doshas present: none detected", joined)

    def test_empty_shadbala_ranking_skipped(self):
        hi = report.build_highlights({}, {"shadbala": {"ranking": []}})
        self.assertEqual([h for h in hi if "Strongest" in h], [])

    def test_all_lines_are_strings(self):
        hi = report.build_highlights(self._full_chart(), self._full_sections())
        self.assertTrue(all(isinstance(h, str) for h in hi))


class TestGetHelper(unittest.TestCase):
    def test_nested_lookup(self):
        self.assertEqual(report._get({"a": {"b": 1}}, "a", "b"), 1)

    def test_missing_key_returns_none(self):
        self.assertIsNone(report._get({"a": {}}, "a", "b"))

    def test_non_dict_midway_returns_none(self):
        self.assertIsNone(report._get({"a": 5}, "a", "b"))

    def test_none_input(self):
        self.assertIsNone(report._get(None, "a"))


if __name__ == "__main__":
    unittest.main()
