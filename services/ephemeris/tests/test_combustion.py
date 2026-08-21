"""
Tests for combustion (Asta) — pure, offline, deterministic.

No Swiss Ephemeris needed: this is longitudinal separation arithmetic against a
small per-planet orb table. Covers the published BPHS orbs, the Mercury/Venus
retrograde tightening, wrap-around separation, the inclusive boundary
(separation <= orb => combust), and the deliberate refusal to fabricate a state
for the Sun (the reference) or the nodes (no disc). Mirrors the discipline of
test_dignities.py: assert the classical facts, the precedence/boundary edges,
and that guards fail loud rather than guess.
"""
from __future__ import annotations

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import combustion as c


class TestOrbTable(unittest.TestCase):
    def test_table_covers_exactly_the_combustible_grahas(self):
        self.assertEqual(set(c.COMBUSTION_ORB), set(c.COMBUSTIBLE))
        self.assertEqual(
            c.COMBUSTIBLE,
            ("moon", "mars", "mercury", "jupiter", "venus", "saturn"),
        )

    def test_published_bphs_orbs(self):
        self.assertEqual(c.COMBUSTION_ORB["moon"], (12.0, 12.0))
        self.assertEqual(c.COMBUSTION_ORB["mars"], (17.0, 17.0))
        self.assertEqual(c.COMBUSTION_ORB["mercury"], (14.0, 12.0))
        self.assertEqual(c.COMBUSTION_ORB["jupiter"], (11.0, 11.0))
        self.assertEqual(c.COMBUSTION_ORB["venus"], (10.0, 8.0))
        self.assertEqual(c.COMBUSTION_ORB["saturn"], (15.0, 15.0))

    def test_sun_is_reference_not_combustible(self):
        self.assertEqual(c.REFERENCE, "sun")
        self.assertNotIn(c.REFERENCE, c.COMBUSTIBLE)

    def test_nodes_are_the_two_shadow_points(self):
        self.assertEqual(c.NODES, ("rahu", "ketu"))

    def test_retrograde_orb_never_wider_than_direct(self):
        for p, (direct, retro) in c.COMBUSTION_ORB.items():
            self.assertLessEqual(retro, direct, p)

    def test_only_mercury_and_venus_tighten_when_retrograde(self):
        for p, (direct, retro) in c.COMBUSTION_ORB.items():
            if p in ("mercury", "venus"):
                self.assertLess(retro, direct, p)
            else:
                self.assertEqual(retro, direct, p)


class TestCombustionOrbFunction(unittest.TestCase):
    def test_mercury_tightens_when_retrograde(self):
        self.assertEqual(c.combustion_orb("mercury"), 14.0)
        self.assertEqual(c.combustion_orb("mercury", retrograde=True), 12.0)

    def test_venus_tightens_when_retrograde(self):
        self.assertEqual(c.combustion_orb("venus"), 10.0)
        self.assertEqual(c.combustion_orb("venus", retrograde=True), 8.0)

    def test_direction_independent_grahas_ignore_retrograde(self):
        for p, orb in (("moon", 12.0), ("mars", 17.0), ("jupiter", 11.0), ("saturn", 15.0)):
            self.assertEqual(c.combustion_orb(p), orb, p)
            self.assertEqual(c.combustion_orb(p, retrograde=True), orb, p)

    def test_case_insensitive(self):
        self.assertEqual(c.combustion_orb("MERCURY"), 14.0)
        self.assertEqual(c.combustion_orb("Venus", retrograde=True), 8.0)


class TestAngularSeparation(unittest.TestCase):
    def test_basic_difference(self):
        self.assertEqual(c.angular_separation(10.0, 20.0), 10.0)
        self.assertEqual(c.angular_separation(280.0, 283.0), 3.0)

    def test_wrap_around_is_shortest_arc(self):
        self.assertEqual(c.angular_separation(359.0, 1.0), 2.0)
        self.assertEqual(c.angular_separation(1.0, 359.0), 2.0)   # symmetric

    def test_symmetry(self):
        self.assertEqual(
            c.angular_separation(100.0, 137.0),
            c.angular_separation(137.0, 100.0),
        )

    def test_never_exceeds_180(self):
        self.assertEqual(c.angular_separation(0.0, 180.0), 180.0)
        self.assertEqual(c.angular_separation(0.0, 181.0), 179.0)
        self.assertEqual(c.angular_separation(0.0, 270.0), 90.0)

    def test_identical_longitudes(self):
        self.assertEqual(c.angular_separation(123.456, 123.456), 0.0)

    def test_normalizes_out_of_range_input(self):
        # 370 -> 10, 730 -> 10  => separation 0
        self.assertEqual(c.angular_separation(370.0, 10.0), 0.0)
        self.assertEqual(c.angular_separation(-10.0, 350.0), 0.0)


class TestCombustionState(unittest.TestCase):
    def test_result_shape(self):
        r = c.combustion_state("mercury", 283.0, 280.0)
        self.assertEqual(
            set(r),
            {"planet", "reference", "separation", "orb",
             "combust", "retrograde", "retrograde_orb_applied"},
        )
        self.assertEqual(r["planet"], "mercury")
        self.assertEqual(r["reference"], "sun")

    def test_close_planet_is_combust(self):
        r = c.combustion_state("mercury", 283.0, 280.0)   # 3 deg from Sun
        self.assertEqual(r["separation"], 3.0)
        self.assertEqual(r["orb"], 14.0)
        self.assertTrue(r["combust"])

    def test_far_planet_is_not_combust(self):
        r = c.combustion_state("saturn", 300.0, 280.0)    # 20 deg, orb 15
        self.assertEqual(r["separation"], 20.0)
        self.assertFalse(r["combust"])

    def test_boundary_is_inclusive(self):
        # Moon exactly 12 deg from the Sun: separation == orb => combust (documented).
        r = c.combustion_state("moon", 292.0, 280.0)
        self.assertEqual(r["separation"], 12.0)
        self.assertEqual(r["orb"], 12.0)
        self.assertTrue(r["combust"])

    def test_just_outside_boundary_is_not_combust(self):
        r = c.combustion_state("moon", 292.5, 280.0)      # 12.5 > 12
        self.assertEqual(r["separation"], 12.5)
        self.assertFalse(r["combust"])

    def test_mercury_retrograde_tightening_flips_verdict(self):
        # Mercury 13 deg from the Sun: combust when direct (<=14) but NOT retrograde (>12).
        direct = c.combustion_state("mercury", 293.0, 280.0)
        self.assertTrue(direct["combust"])
        self.assertEqual(direct["orb"], 14.0)
        self.assertFalse(direct["retrograde_orb_applied"])

        retro = c.combustion_state("mercury", 293.0, 280.0, retrograde=True)
        self.assertFalse(retro["combust"])
        self.assertEqual(retro["orb"], 12.0)
        self.assertTrue(retro["retrograde_orb_applied"])

    def test_venus_retrograde_tightening_flips_verdict(self):
        # Venus 9 deg from the Sun: combust direct (<=10) but NOT retrograde (>8).
        self.assertTrue(c.combustion_state("venus", 289.0, 280.0)["combust"])
        self.assertFalse(c.combustion_state("venus", 289.0, 280.0, retrograde=True)["combust"])

    def test_retrograde_orb_applied_false_for_insensitive_grahas(self):
        # A retrograde Jupiter still uses its single orb; the flag reports no refinement.
        r = c.combustion_state("jupiter", 285.0, 280.0, retrograde=True)
        self.assertTrue(r["retrograde"])
        self.assertFalse(r["retrograde_orb_applied"])
        self.assertEqual(r["orb"], 11.0)

    def test_wrap_around_near_zero(self):
        # Sun at 359, Mars at 2 => 3 deg apart across the 0/360 seam.
        r = c.combustion_state("mars", 2.0, 359.0)
        self.assertEqual(r["separation"], 3.0)
        self.assertTrue(r["combust"])


class TestGuards(unittest.TestCase):
    def test_sun_rejected_everywhere(self):
        with self.assertRaises(ValueError):
            c.combustion_orb("sun")
        with self.assertRaises(ValueError):
            c.combustion_state("sun", 280.0, 280.0)

    def test_nodes_rejected(self):
        for node in ("rahu", "ketu", "RAHU", "Ketu"):
            with self.assertRaises(ValueError):
                c.combustion_state(node, 50.0, 280.0)
            with self.assertRaises(ValueError):
                c.combustion_orb(node)

    def test_unknown_body_rejected(self):
        with self.assertRaises(ValueError):
            c.combustion_orb("pluto")
        with self.assertRaises(ValueError):
            c.combustion_state("chiron", 10.0, 280.0)

    def test_error_messages_explain_why(self):
        with self.assertRaises(ValueError) as ctx:
            c.combustion_orb("sun")
        self.assertIn("reference", str(ctx.exception).lower())
        with self.assertRaises(ValueError) as ctx:
            c.combustion_orb("rahu")
        self.assertIn("shadow", str(ctx.exception).lower())


class TestConventions(unittest.TestCase):
    def setUp(self):
        self.c = c.conventions()

    def test_identity_and_reference(self):
        self.assertEqual(self.c["system"], "parashari_combustion_asta")
        self.assertEqual(self.c["reference"], "sun")

    def test_orbs_reported_with_both_directions(self):
        self.assertEqual(self.c["orbs_degrees"]["mercury"], {"direct": 14.0, "retrograde": 12.0})
        self.assertEqual(self.c["orbs_degrees"]["venus"], {"direct": 10.0, "retrograde": 8.0})
        self.assertEqual(self.c["orbs_degrees"]["mars"], {"direct": 17.0, "retrograde": 17.0})

    def test_boundary_documented_as_inclusive(self):
        self.assertIn("inclusive", self.c["boundary"].lower())

    def test_cazimi_flagged_out_of_scope(self):
        self.assertEqual(self.c["cazimi"]["convention"], "out_of_scope")

    def test_verification_flags_source_variance(self):
        v = self.c["verification"].lower()
        self.assertIn("parashara", v)
        self.assertIn("vary", v)

    def test_serializable(self):
        self.assertTrue(json.dumps(self.c))


class TestPropertySweep(unittest.TestCase):
    def test_every_combustible_graha_yields_a_valid_state(self):
        for p in c.COMBUSTIBLE:
            for offset in (0.0, 5.0, 45.0, 90.0, 179.0):
                for lon in (offset, (280.0 + offset) % 360.0):
                    r = c.combustion_state(p, lon, 280.0)
                    self.assertIsInstance(r["combust"], bool)
                    self.assertTrue(0.0 <= r["separation"] <= 180.0)
                    self.assertGreater(r["orb"], 0.0)

    def test_combust_iff_within_orb(self):
        # Independent re-derivation of the verdict for every graha at several arcs.
        for p in c.COMBUSTIBLE:
            orb = c.combustion_orb(p)
            for sep in (0.0, orb - 1.0, orb, orb + 1.0, 90.0):
                lon = (280.0 + sep) % 360.0
                r = c.combustion_state(p, lon, 280.0)
                self.assertEqual(r["combust"], sep <= orb, (p, sep))


if __name__ == "__main__":
    unittest.main(verbosity=2)
