"""PURE tier: report composition + report-contract REGRESSION (no web deps).

This is the regression guard the task calls for: it proves the report the API
returns stays compatible with the engine's existing, frozen report contract. It
runs the API's own ``compute_report`` over the engine's offline chart builder and
asserts the result passes the engine's ``report_contract.validate_report``
verbatim — so if the envelope shape ever drifts, this fails loudly.

It needs no Swiss Ephemeris and no web framework, so it runs anywhere.
"""

from __future__ import annotations

import unittest

import _support  # noqa: F401 — path bootstrap
from _support import build_valid_chart, compute_report
from app import engine_bridge as eb


class ReportContractRegressionTests(unittest.TestCase):
    def setUp(self):
        self.chart = build_valid_chart()

    def test_full_report_conforms_to_frozen_contract(self):
        report = compute_report(self.chart)
        violations = eb.report_contract.validate_report(report)
        self.assertEqual(violations, [], f"contract violations: {violations}")
        self.assertTrue(eb.report_contract.is_valid_report(report))

    def test_envelope_has_expected_top_level_shape(self):
        report = compute_report(self.chart)
        self.assertEqual(
            set(report.keys()),
            {"report_version", "conventions", "chart", "sections",
             "highlights", "verification"},
        )
        self.assertEqual(report["report_version"], eb.REPORT_VERSION)

    def test_all_known_sections_present_by_default(self):
        # full_report requests every section; partial charts degrade honestly
        # to {"available": false, ...} rather than being dropped or faked.
        report = compute_report(self.chart)
        self.assertEqual(set(report["sections"].keys()), set(eb.DERIVED_SECTIONS))

    def test_section_subset_is_honored_and_still_valid(self):
        report = compute_report(self.chart, sections=["aspects", "dignities"])
        self.assertEqual(set(report["sections"].keys()), {"aspects", "dignities"})
        self.assertEqual(eb.report_contract.validate_report(report), [])

    def test_varga_subset_and_node_option_pass_through(self):
        report = compute_report(
            self.chart, sections=["vargas"], vargas=["D1", "D9"],
            node_aspects="five_seven_nine",
        )
        self.assertEqual(eb.report_contract.validate_report(report), [])
        vargas_section = report["sections"]["vargas"]
        # The vargas engine ran (not degraded) and honored the requested subset.
        self.assertIn("charts", vargas_section)
        self.assertEqual(set(vargas_section["charts"].keys()), {"D1", "D9"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
