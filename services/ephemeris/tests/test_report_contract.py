"""
Tests for astrova_ephemeris.report_contract — the frozen composite-report
envelope contract. Pure/offline: builds real reports via service.full_report
over test-builder charts (no Swiss Ephemeris) and checks that every genuine
shape conforms, that each deliberately-mangled envelope part is caught with a
specific violation, that the validator never raises on malformed input, and
that schema()/conventions()/version are self-consistent.
"""
from __future__ import annotations

import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))  # for reusing sibling test helpers

from astrova_ephemeris import report as _report
from astrova_ephemeris import report_contract as rc
from astrova_ephemeris import service
from astrova_ephemeris.errors import ReportContractError

from test_service_shadbala import make_full_chart, _BIRTH

# A complete natal chart: ascendant + all seven classical grahas + the nodes,
# each with a real speed. This matches the shape a production calculate_chart
# emits, so full_report exercises every section for real.
_SPECS_FULL = {
    "sun": (285.0, 1.0), "moon": (42.0, 12.0), "mars": (140.0, 0.5),
    "mercury": (300.0, -0.2), "jupiter": (185.0, 0.1), "venus": (330.0, 1.1),
    "saturn": (310.0, -0.08), "rahu": (95.0, -0.05), "ketu": (275.0, -0.05),
}
# A deliberately partial chart (missing Mercury + Venus): Ashtakavarga/Shadbala
# will degrade to {"available": false, ...} while Vargas/Aspects/Yogas still run.
_SPECS_PARTIAL = {k: v for k, v in _SPECS_FULL.items()
                  if k not in ("mercury", "venus")}

CHART_FULL = make_full_chart(100.0, _SPECS_FULL, birth=_BIRTH)
CHART_PARTIAL = make_full_chart(100.0, _SPECS_PARTIAL, birth=_BIRTH)
TRANSIT = make_full_chart(120.0, _SPECS_FULL, birth=_BIRTH)


def _valid_report():
    """A fresh, real, all-sections report to mangle in negative tests."""
    return service.full_report(CHART_FULL, transit_chart=TRANSIT)


# --------------------------------------------------------------------------- #
# Positive: every genuine report shape conforms.
# --------------------------------------------------------------------------- #
class TestRealReportsConform(unittest.TestCase):
    def test_full_all_sections(self):
        rep = service.full_report(CHART_FULL)
        self.assertEqual(rc.validate_report(rep), [])
        self.assertTrue(rc.is_valid_report(rep))

    def test_with_transits_gochara_available(self):
        rep = service.full_report(CHART_FULL, transit_chart=TRANSIT)
        # gochara actually ran (carries conventions, not an unavailable wrapper)
        self.assertIn("conventions", rep["sections"]["gochara"])
        self.assertEqual(rc.validate_report(rep), [])

    def test_partial_chart_mixed_availability_still_conforms(self):
        rep = service.full_report(CHART_PARTIAL)
        secs = rep["sections"]
        # At least one section degraded honestly and at least one still ran.
        degraded = [k for k, v in secs.items() if v.get("available") is False]
        ran = [k for k, v in secs.items() if "conventions" in v]
        self.assertTrue(degraded, "expected some section to degrade on a partial chart")
        self.assertTrue(ran, "expected some section to still run on a partial chart")
        self.assertEqual(rc.validate_report(rep), [])

    def test_subset_via_include(self):
        rep = service.full_report(CHART_FULL, include=["vargas", "shadbala"])
        self.assertEqual(set(rep["sections"]), {"vargas", "shadbala"})
        self.assertEqual(rc.validate_report(rep), [])

    def test_single_section_subset(self):
        rep = service.full_report(CHART_FULL, include=["aspects"])
        self.assertEqual(set(rep["sections"]), {"aspects"})
        self.assertEqual(rc.validate_report(rep), [])

    def test_gochara_requested_without_transit_is_valid_unavailable(self):
        rep = service.full_report(CHART_FULL, include=["gochara"])
        self.assertFalse(rep["sections"]["gochara"]["available"])
        self.assertIn("reason", rep["sections"]["gochara"])
        self.assertEqual(rc.validate_report(rep), [])

    def test_report_is_json_serializable_and_valid(self):
        rep = _valid_report()
        round_tripped = json.loads(json.dumps(rep))
        self.assertEqual(rc.validate_report(round_tripped), [])

    def test_assert_valid_is_silent_on_real_report(self):
        rc.assert_valid_report(_valid_report())  # must not raise


# --------------------------------------------------------------------------- #
# Negative: each mangled envelope part is caught with a specific violation.
# Helper asserts (a) the report is now invalid and (b) some violation mentions
# the expected path fragment.
# --------------------------------------------------------------------------- #
class TestMangledEnvelopeCaught(unittest.TestCase):
    def _expect_violation(self, rep, path_fragment):
        errs = rc.validate_report(rep)
        self.assertTrue(errs, "expected at least one violation")
        self.assertTrue(any(path_fragment in e for e in errs),
                        f"no violation mentioned {path_fragment!r}; got {errs}")
        return errs

    def test_non_dict_report(self):
        self._expect_violation("not a dict", "report:")

    def test_missing_top_level_key(self):
        rep = _valid_report()
        del rep["highlights"]
        self._expect_violation(rep, "missing required key 'highlights'")

    def test_unexpected_top_level_key(self):
        rep = _valid_report()
        rep["surprise"] = 1
        self._expect_violation(rep, "unexpected key 'surprise'")

    def test_wrong_report_version(self):
        rep = _valid_report()
        rep["report_version"] = 999
        self._expect_violation(rep, "report.report_version")

    def test_report_version_bool_rejected(self):
        # bool must not satisfy the version const (True == 1 in Python).
        rep = _valid_report()
        rep["report_version"] = True
        self._expect_violation(rep, "report.report_version")

    def test_conventions_system_wrong(self):
        rep = _valid_report()
        rep["conventions"]["system"] = "something_else"
        self._expect_violation(rep, "report.conventions.system")

    def test_conventions_extra_key_forbidden(self):
        rep = _valid_report()
        rep["conventions"]["extra"] = 1
        self._expect_violation(rep, "report.conventions: unexpected key 'extra'")

    def test_conventions_sections_altered(self):
        rep = _valid_report()
        rep["conventions"]["sections"] = ["vargas"]  # not the full frozen list
        self._expect_violation(rep, "report.conventions.sections")

    def test_chart_missing_planets(self):
        rep = _valid_report()
        del rep["chart"]["planets"]
        self._expect_violation(rep, "report.chart: missing required key 'planets'")

    def test_chart_not_an_object(self):
        rep = _valid_report()
        rep["chart"] = []
        self._expect_violation(rep, "report.chart: expected object")

    def test_sections_unknown_key(self):
        rep = _valid_report()
        rep["sections"]["not_a_section"] = {"conventions": {}}
        self._expect_violation(rep, "unknown section key 'not_a_section'")

    def test_section_value_not_object(self):
        rep = _valid_report()
        rep["sections"]["vargas"] = "oops"
        self._expect_violation(rep, "report.sections.vargas")

    def test_unavailable_section_missing_reason(self):
        rep = _valid_report()
        rep["sections"]["gochara"] = {"available": False}
        self._expect_violation(rep, "unavailable section missing 'reason'")

    def test_unavailable_section_reason_not_str(self):
        rep = _valid_report()
        rep["sections"]["gochara"] = {"available": False, "reason": 7}
        self._expect_violation(rep, "report.sections.gochara.reason")

    def test_engine_section_missing_conventions(self):
        rep = _valid_report()
        rep["sections"]["vargas"] = {"positions": {}}  # ran-like but no conventions
        self._expect_violation(rep, "engine section missing 'conventions'")

    def test_highlights_not_list(self):
        rep = _valid_report()
        rep["highlights"] = "one line"
        self._expect_violation(rep, "report.highlights: expected list")

    def test_highlights_item_not_str(self):
        rep = _valid_report()
        rep["highlights"] = ["ok", 3]
        self._expect_violation(rep, "report.highlights[1]")

    def test_verification_missing_key(self):
        rep = _valid_report()
        del rep["verification"]["note"]
        self._expect_violation(rep, "report.verification: missing required key 'note'")

    def test_verification_pending_contains_non_section(self):
        rep = _valid_report()
        rep["verification"]["pending_stage1_crosscheck"] = ["not_a_section"]
        self._expect_violation(rep, "report.verification.pending_stage1_crosscheck[0]")

    def test_verification_deferred_item_extra_key(self):
        rep = _valid_report()
        rep["verification"]["deferred"] = [
            {"section": _report.DERIVED_SECTIONS[0], "name": "x",
             "reason": "y", "junk": 1}]
        self._expect_violation(rep, "unexpected key 'junk'")

    def test_verification_deferred_section_invalid(self):
        rep = _valid_report()
        rep["verification"]["deferred"] = [
            {"section": "nope", "name": None, "reason": None}]
        self._expect_violation(rep, "report.verification.deferred[0].section")

    def test_per_section_wrong_type(self):
        rep = _valid_report()
        rep["verification"]["per_section"] = [
            {"section": _report.DERIVED_SECTIONS[0], "system": "x",
             "pending_stage1_crosscheck": "yes"}]  # should be bool
        self._expect_violation(
            rep, "report.verification.per_section[0].pending_stage1_crosscheck")

    def test_per_section_extra_key_forbidden(self):
        rep = _valid_report()
        rep["verification"]["per_section"] = [
            {"section": _report.DERIVED_SECTIONS[0], "system": "x",
             "pending_stage1_crosscheck": True, "sneaky": 1}]
        self._expect_violation(rep, "unexpected key 'sneaky'")

    def test_multiple_violations_all_reported(self):
        rep = _valid_report()
        del rep["highlights"]
        rep["report_version"] = 999
        errs = rc.validate_report(rep)
        self.assertGreaterEqual(len(errs), 2)


# --------------------------------------------------------------------------- #
# assert_valid_report behavior
# --------------------------------------------------------------------------- #
class TestAssertValidReport(unittest.TestCase):
    def test_raises_report_contract_error(self):
        rep = _valid_report()
        del rep["conventions"]
        with self.assertRaises(ReportContractError):
            rc.assert_valid_report(rep)

    def test_error_message_lists_violations(self):
        with self.assertRaises(ReportContractError) as ctx:
            rc.assert_valid_report(None)
        msg = str(ctx.exception)
        self.assertIn("envelope contract", msg)
        self.assertIn("violation", msg)

    def test_silent_on_valid(self):
        self.assertIsNone(rc.assert_valid_report(_valid_report()))


# --------------------------------------------------------------------------- #
# Validator robustness: never raises, always returns a list.
# --------------------------------------------------------------------------- #
class TestValidatorRobustness(unittest.TestCase):
    def test_tolerates_arbitrary_malformed_input(self):
        for bad in (None, 42, 3.14, True, "nope", [], (), {"x": 1},
                    {"report_version": {}}, [1, 2, 3]):
            out = rc.validate_report(bad)
            self.assertIsInstance(out, list)

    def test_deeply_nested_garbage_does_not_raise(self):
        rep = _valid_report()
        rep["sections"]["vargas"] = {"conventions": {"nested": {"deep": [object()]}}}
        # object() is not JSON but the envelope check must still not raise.
        out = rc.validate_report(rep)
        self.assertIsInstance(out, list)

    def test_is_valid_report_matches_validate(self):
        rep = _valid_report()
        self.assertEqual(rc.is_valid_report(rep), rc.validate_report(rep) == [])


# --------------------------------------------------------------------------- #
# schema(), conventions(), and version pinning
# --------------------------------------------------------------------------- #
class TestSchemaAndConventions(unittest.TestCase):
    def test_version_pinned_to_report(self):
        self.assertEqual(rc.REPORT_CONTRACT_VERSION, _report.REPORT_VERSION)

    def test_schema_shape(self):
        s = rc.schema()
        self.assertEqual(s["contract_version"], _report.REPORT_VERSION)
        self.assertEqual(s["sections_universe"], list(_report.DERIVED_SECTIONS))
        self.assertEqual(s["envelope"]["kind"], "dict")
        self.assertIn("report_version", s["envelope"]["required"])

    def test_schema_is_json_serializable(self):
        # Proves _serialize dropped the callables in custom nodes.
        json.dumps(rc.schema())

    def test_schema_custom_node_has_no_callable(self):
        sections_spec = rc.schema()["envelope"]["required"]["sections"]
        self.assertEqual(sections_spec["kind"], "custom")
        self.assertNotIn("check", sections_spec)
        self.assertIn("describe", sections_spec)

    def test_conventions_shape(self):
        c = rc.conventions()
        self.assertEqual(c["system"], "astrova_report_contract")
        self.assertEqual(c["contract_version"], _report.REPORT_VERSION)
        self.assertIn("scope", c)
        self.assertIn("verification", c)

    def test_conventions_json_serializable(self):
        json.dumps(rc.conventions())


if __name__ == "__main__":
    unittest.main(verbosity=2)
