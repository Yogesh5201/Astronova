"""
Pure, offline tests for the stage-1 cross-check harness (astrova_ephemeris.stage1).

No Swiss Ephemeris and no network: the harness enumerates pure-layer engine
tables/algorithms and compares them against an in-memory reference bundle. These
tests exercise the MACHINERY (enumeration is live, comparison never widens,
malformed input never crashes, the production-trust gate is honest); they assert
nothing about the correctness of any astrological value — that is precisely what
the harness exists to have a human verify.
"""
from __future__ import annotations

import copy
import json
import unittest

from astrova_ephemeris import stage1
from astrova_ephemeris import ashtakavarga as av
from astrova_ephemeris import gochara as go
from astrova_ephemeris import dignities as dig
from astrova_ephemeris import vargas as vg
from astrova_ephemeris import report as report_mod


def _sourced_bundle(claims, *, pin=True, only_tier=None):
    """A bundle that copies each engine value back with a source — used to drive
    the comparator through its happy path. (Copying is fine HERE because we are
    testing the machinery, not certifying a value.)"""
    entries = {}
    for c in claims:
        if only_tier is not None and c["tier"] != only_tier:
            continue
        entries[c["id"]] = {"value": copy.deepcopy(c["engine_value"]),
                            "source": "unit-test authority"}
    bundle = {"claims": entries}
    if pin:
        bundle["engine_digest"] = stage1.digest()
    return bundle


class TestEnumeration(unittest.TestCase):
    def setUp(self):
        self.claims = stage1.claims()

    def test_nonempty_unique_sorted(self):
        self.assertTrue(self.claims)
        ids = [c["id"] for c in self.claims]
        self.assertEqual(len(ids), len(set(ids)), "claim ids must be unique")
        self.assertEqual(ids, sorted(ids), "claims must be returned sorted by id")

    def test_required_keys_and_domains(self):
        for c in self.claims:
            for k in ("id", "engine", "tier", "kind", "engine_value", "description"):
                self.assertIn(k, c, c.get("id"))
            self.assertIn(c["tier"], (stage1.TIER_UNDISPUTED, stage1.TIER_FLAGGED))
            self.assertIn(c["kind"], ("discrete", "numeric"))
            if c["kind"] == "numeric":
                self.assertIsInstance(c["tol"], float)

    def test_json_serializable(self):
        json.dumps(self.claims, ensure_ascii=False)  # must not raise

    def test_every_flagging_engine_has_a_flagged_claim(self):
        flagged = {c["engine"] for c in self.claims if c["tier"] == stage1.TIER_FLAGGED}
        for eng in ("ashtakavarga", "gochara", "dignities", "shadbala", "yogas", "vargas"):
            self.assertIn(eng, flagged, f"{eng} should contribute a flagged claim")

    def test_snapshot_counts_match(self):
        snap = stage1.engine_snapshot()
        self.assertEqual(snap["counts"]["total"], len(self.claims))
        self.assertEqual(snap["counts"]["convention_flagged"],
                         sum(1 for c in self.claims if c["tier"] == stage1.TIER_FLAGGED))
        self.assertEqual(snap["report_version"], report_mod.REPORT_VERSION)
        self.assertEqual(snap["engine_digest"], stage1.digest())


class TestLiveExtraction(unittest.TestCase):
    """Proves each claim is read LIVE from its engine — not a hand-copied duplicate
    that could silently drift."""

    def _value(self, cid):
        for c in stage1.claims():
            if c["id"] == cid:
                return c["engine_value"]
        self.fail(f"claim {cid} not found")

    def test_ashtakavarga_cell_matches_engine(self):
        expected = list(av.BENEFIC_PLACES["sun"]["moon"])
        self.assertEqual(self._value("ashtakavarga.benefic_places.sun.moon"), expected)

    def test_gochara_vedha_matches_engine(self):
        # engine stores {fav_house: vedha_house}; harness canonicalizes to sorted pairs
        expected = stage1._canon(go.VEDHA_HOUSES["moon"])
        self.assertEqual(self._value("gochara.vedha_houses.moon"), expected)

    def test_dignities_moolatrikona_matches_engine(self):
        sign, start, end = dig.MOOLATRIKONA["mercury"]
        self.assertEqual(self._value("dignities.moolatrikona.mercury"), [sign, start, end])

    def test_varga_sample_matches_engine(self):
        lon = stage1.SAMPLE_LONGITUDES[0]
        tag = f"{lon:g}".replace(".", "_")
        self.assertEqual(self._value(f"vargas.D9.lon{tag}"),
                         vg.divisional_sign_index(lon, "D9"))


class TestDigestStability(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(stage1.digest(), stage1.digest())
        self.assertRegex(stage1.digest(), r"^[0-9a-f]{64}$")


class TestTemplate(unittest.TestCase):
    def setUp(self):
        self.templ = stage1.template_bundle()

    def test_values_blank_and_engine_value_quarantined(self):
        for cid, entry in self.templ["claims"].items():
            self.assertIsNone(entry["value"], cid)
            self.assertIn("_engine_value_reference_only", entry)
            self.assertIn("_DO_NOT_COPY", entry)

    def test_pinned_and_versioned(self):
        self.assertEqual(self.templ["engine_digest"], stage1.digest())
        self.assertEqual(self.templ["report_version"], report_mod.REPORT_VERSION)

    def test_blank_template_is_all_pending_and_untrusted(self):
        r = stage1.crosscheck(self.templ)
        self.assertEqual(r["counts"][stage1.PENDING], r["counts"]["total"])
        self.assertEqual(r["counts"][stage1.MISMATCH], 0)
        self.assertFalse(r["production_trust"]["ok"])


class TestCrosscheckStatuses(unittest.TestCase):
    def setUp(self):
        self.claims = stage1.claims()

    def test_perfect_sourced_bundle_is_trusted(self):
        r = stage1.crosscheck(_sourced_bundle(self.claims))
        self.assertEqual(r["counts"][stage1.VERIFIED], r["counts"]["total"])
        self.assertEqual(r["counts"][stage1.MISMATCH], 0)
        self.assertTrue(r["production_trust"]["ok"])
        self.assertEqual(r["production_trust"]["blockers"], [])

    def test_matching_values_without_source_are_unsourced(self):
        b = _sourced_bundle(self.claims)
        for entry in b["claims"].values():
            entry["source"] = "   "  # whitespace-only counts as no source
        r = stage1.crosscheck(b)
        self.assertEqual(r["counts"][stage1.UNSOURCED], r["counts"]["total"])
        self.assertFalse(r["production_trust"]["ok"])

    def test_single_wrong_value_is_one_mismatch(self):
        b = _sourced_bundle(self.claims)
        victim = self.claims[0]["id"]
        b["claims"][victim]["value"] = "___definitely_not_the_value___"
        r = stage1.crosscheck(b)
        self.assertEqual(r["counts"][stage1.MISMATCH], 1)
        self.assertFalse(r["production_trust"]["ok"])
        self.assertTrue(any(victim in blk for blk in r["production_trust"]["blockers"]))

    def test_flagged_complete_but_undisputed_pending_is_still_trusted(self):
        # Sourcing only the convention-flagged claims is enough for production
        # trust: undisputed claims are asserted at import and do not gate.
        b = _sourced_bundle(self.claims, only_tier=stage1.TIER_FLAGGED)
        r = stage1.crosscheck(b)
        self.assertEqual(r["counts"][stage1.MISMATCH], 0)
        self.assertEqual(r["convention_flagged"]["verified"],
                         r["convention_flagged"]["total"])
        self.assertTrue(r["production_trust"]["ok"])

    def test_partial_flagged_is_not_trusted(self):
        b = _sourced_bundle(self.claims, only_tier=stage1.TIER_FLAGGED)
        # drop one flagged entry -> incomplete
        some_flagged = next(c["id"] for c in self.claims
                            if c["tier"] == stage1.TIER_FLAGGED)
        del b["claims"][some_flagged]
        r = stage1.crosscheck(b)
        self.assertLess(r["convention_flagged"]["verified"],
                        r["convention_flagged"]["total"])
        self.assertFalse(r["production_trust"]["ok"])
        self.assertTrue(r["production_trust"]["blockers"])


class TestNumericToleranceRespectedNotWidened(unittest.TestCase):
    """The numeric comparator honours each claim's declared tolerance but the
    harness exposes NO way to widen it, and integer fields never get slack."""

    def _naisargika_bundle(self, delta):
        claims = stage1.claims()
        b = _sourced_bundle(claims)
        val = copy.deepcopy(
            next(c["engine_value"] for c in claims
                 if c["id"] == "shadbala.naisargika_bala"))
        # val is canonical [[name, number], ...]; nudge the first number.
        val[0][1] = val[0][1] + delta
        b["claims"]["shadbala.naisargika_bala"]["value"] = val
        return stage1.crosscheck(b)

    def test_within_tolerance_passes(self):
        # naisargika tol is 0.01; +0.005 must still verify.
        r = self._naisargika_bundle(0.005)
        self.assertEqual(r["counts"][stage1.MISMATCH], 0)

    def test_beyond_tolerance_mismatches(self):
        r = self._naisargika_bundle(0.05)
        self.assertEqual(r["counts"][stage1.MISMATCH], 1)

    def test_integer_field_needs_exact_match(self):
        # A moolatrikona claim is [sign_int, start_deg, end_deg]; the sign index
        # must match exactly even though the claim is numeric (tol only floats).
        claims = stage1.claims()
        b = _sourced_bundle(claims)
        cid = "dignities.moolatrikona.sun"
        val = copy.deepcopy(next(c["engine_value"] for c in claims if c["id"] == cid))
        val[0] = val[0] + 1  # wrong sign index by one
        b["claims"][cid]["value"] = val
        r = stage1.crosscheck(b)
        self.assertEqual(r["counts"][stage1.MISMATCH], 1)

    def test_crosscheck_takes_no_tolerance_argument(self):
        # There is deliberately no lever to widen tolerance at check time.
        import inspect
        sig = inspect.signature(stage1.crosscheck)
        self.assertEqual(list(sig.parameters), ["bundle"])


class TestStaleness(unittest.TestCase):
    def test_wrong_pinned_digest_is_stale_and_untrusted(self):
        b = _sourced_bundle(stage1.claims(), pin=False)
        b["engine_digest"] = "deadbeef"
        r = stage1.crosscheck(b)
        self.assertTrue(r["stale"])
        self.assertFalse(r["production_trust"]["ok"])

    def test_unpinned_bundle_can_still_be_trusted_but_flags_none(self):
        b = _sourced_bundle(stage1.claims(), pin=False)  # no engine_digest
        r = stage1.crosscheck(b)
        self.assertIsNone(r["stale"])
        self.assertTrue(r["production_trust"]["ok"])


class TestRobustness(unittest.TestCase):
    def test_malformed_input_never_raises(self):
        for junk in (None, 42, "nope", [], {"claims": "bad"},
                     {"claims": {"x": 1}}, {"claims": {"y": {"value": 3}}}):
            r = stage1.crosscheck(junk)
            self.assertIn("production_trust", r)
            self.assertFalse(r["production_trust"]["ok"])

    def test_crosscheck_does_not_mutate_bundle(self):
        b = _sourced_bundle(stage1.claims())
        before = copy.deepcopy(b)
        stage1.crosscheck(b)
        self.assertEqual(b, before)


class TestConventionsAndSummary(unittest.TestCase):
    def test_conventions_shape(self):
        c = stage1.conventions()
        self.assertEqual(c["system"], "astrova_stage1_crosscheck")
        for k in ("harness_version", "report_version", "scope", "verification"):
            self.assertIn(k, c)

    def test_summary_mentions_production_trust(self):
        s = stage1.summarize(stage1.crosscheck(stage1.template_bundle()))
        self.assertIn("PRODUCTION TRUST", s)


if __name__ == "__main__":
    unittest.main()
