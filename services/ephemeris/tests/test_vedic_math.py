"""
Unit + property tests for the pure Vedic derivations (offline).

Signs, nakshatras and padas are deterministic arithmetic on an angle, so we can
test exact known placements AND assert invariants across a dense sweep of the
whole circle (the "property tests" the spec asks for).
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import vedic_math as vm


class TestNormalize(unittest.TestCase):
    def test_wraps_into_range(self):
        self.assertAlmostEqual(vm.normalize_longitude(-10.0), 350.0, places=9)
        self.assertAlmostEqual(vm.normalize_longitude(370.0), 10.0, places=9)
        self.assertAlmostEqual(vm.normalize_longitude(360.0), 0.0, places=9)
        self.assertAlmostEqual(vm.normalize_longitude(725.0), 5.0, places=9)


class TestSigns(unittest.TestCase):
    def test_sign_index_boundaries(self):
        self.assertEqual(vm.sign_index(0.0), 0)      # Aries starts
        self.assertEqual(vm.sign_index(29.999), 0)
        self.assertEqual(vm.sign_index(30.0), 1)     # Taurus starts
        self.assertEqual(vm.sign_index(100.0), 3)    # Cancer
        self.assertEqual(vm.sign_index(359.999), 11)  # Pisces

    def test_rashi_known_placement(self):
        r = vm.rashi(100.0)
        self.assertEqual(r["number"], 4)
        self.assertEqual(r["name"], "Cancer")
        self.assertEqual(r["sanskrit"], "Karka")
        self.assertEqual(r["lord"], "moon")
        self.assertAlmostEqual(r["degree_in_sign"], 10.0, places=6)

    def test_rashi_capricorn(self):
        r = vm.rashi(287.1234)
        self.assertEqual(r["number"], 10)
        self.assertEqual(r["name"], "Capricorn")


class TestNakshatras(unittest.TestCase):
    def test_known_shravana(self):
        # 287.1234 -> Shravana (#22), pada 3 (validated reference placement)
        n = vm.nakshatra(287.1234)
        self.assertEqual(n["number"], 22)
        self.assertEqual(n["name"], "Shravana")
        self.assertEqual(n["lord"], "moon")
        self.assertEqual(n["pada"], 3)

    def test_first_nakshatra_ashwini(self):
        n = vm.nakshatra(0.0)
        self.assertEqual(n["number"], 1)
        self.assertEqual(n["name"], "Ashwini")
        self.assertEqual(n["lord"], "ketu")
        self.assertEqual(n["pada"], 1)

    def test_last_nakshatra_revati(self):
        n = vm.nakshatra(359.999)
        self.assertEqual(n["number"], 27)
        self.assertEqual(n["name"], "Revati")
        self.assertEqual(n["pada"], 4)

    def test_pada_progression_within_first_nakshatra(self):
        # Interior values only — the exact pada boundaries (3.333.., 6.667..,
        # 10.0) are irrational/binary-unrepresentable, so asserting on them
        # tests float representation, not the derivation. Real longitudes never
        # land exactly on a boundary.
        self.assertEqual(vm.pada(1.0), 1)
        self.assertEqual(vm.pada(4.0), 2)
        self.assertEqual(vm.pada(7.0), 3)
        self.assertEqual(vm.pada(11.0), 4)
        self.assertEqual(vm.pada(13.6), 1)  # rolled into Bharani, pada 1


class TestArcConstants(unittest.TestCase):
    def test_arc_widths(self):
        self.assertAlmostEqual(vm.NAKSHATRA_ARC, 13.3333333, places=6)
        self.assertAlmostEqual(vm.PADA_ARC, 3.3333333, places=6)
        self.assertEqual(vm.SIGN_ARC, 30.0)

    def test_table_sizes(self):
        self.assertEqual(len(vm.RASHIS), 12)
        self.assertEqual(len(vm.NAKSHATRAS), 27)


class TestInvariantSweep(unittest.TestCase):
    """Property tests: every longitude on the circle must yield valid derivations."""

    def _sweep(self):
        # dense sweep + deliberately awkward offsets and a few out-of-range values
        step = 0.05
        x = 0.0
        while x < 360.0:
            yield x
            x += step
        for extra in (-0.0001, -45.0, 360.0, 719.9999, 400.0):
            yield extra

    def test_sign_always_1_to_12_and_consistent(self):
        for lon in self._sweep():
            r = vm.rashi(lon)
            self.assertTrue(1 <= r["number"] <= 12, f"sign out of range at {lon}")
            self.assertEqual(r["number"], vm.sign_index(lon) + 1, f"sign mismatch at {lon}")
            self.assertTrue(0.0 <= r["degree_in_sign"] < 30.0 + 1e-6, f"deg_in_sign at {lon}")

    def test_nakshatra_always_1_to_27_and_consistent(self):
        for lon in self._sweep():
            n = vm.nakshatra(lon)
            self.assertTrue(1 <= n["number"] <= 27, f"nakshatra out of range at {lon}")
            self.assertEqual(n["number"], vm.nakshatra_index(lon) + 1, f"nak mismatch at {lon}")

    def test_pada_always_1_to_4(self):
        for lon in self._sweep():
            p = vm.pada(lon)
            self.assertIn(p, (1, 2, 3, 4), f"pada out of range at {lon}: {p}")

    def test_every_nakshatra_lord_in_vimshottari_set(self):
        lords = {row[2] for row in vm.NAKSHATRAS}
        self.assertEqual(
            lords,
            {"ketu", "venus", "sun", "moon", "mars", "rahu", "jupiter", "saturn", "mercury"},
        )


if __name__ == "__main__":
    unittest.main()
