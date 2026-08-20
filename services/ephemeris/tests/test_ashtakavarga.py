"""
Pure, offline tests for the Ashtakavarga engine (astrova_ephemeris.ashtakavarga).

No Swiss Ephemeris, no data files — just the deterministic bindu arithmetic and
its classical invariants. Run via `python tests/run_tests.py` or
`python -m unittest tests.test_ashtakavarga`.
"""
from __future__ import annotations

import os
import sys
import random
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import ashtakavarga as av
from astrova_ephemeris import vedic_math as vm

ARI, TAU, GEM, CAN, LEO, VIR, LIB, SCO, SAG, CAP, AQU, PIS = range(12)


def all_in(sign: int) -> dict:
    """Every contributor placed in the same 0-based sign."""
    return {c: sign % 12 for c in av.CONTRIBUTORS}


def rot(seq, d: int):
    """Rotate a 12-tuple forward by d signs (index i -> i+d)."""
    n = len(seq)
    return tuple(seq[(i - d) % n] for i in range(n))


def random_config(rng: random.Random) -> dict:
    return {c: rng.randrange(12) for c in av.CONTRIBUTORS}


class TestImportAnchors(unittest.TestCase):
    def test_subjects_are_seven_classical_grahas(self):
        self.assertEqual(av.CLASSICAL_GRAHAS,
                         ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"))
        self.assertEqual(tuple(av.BENEFIC_PLACES), av.CLASSICAL_GRAHAS)

    def test_eight_contributors_include_ascendant(self):
        self.assertEqual(len(av.CONTRIBUTORS), 8)
        self.assertIn("ascendant", av.CONTRIBUTORS)
        self.assertEqual(av.CONTRIBUTORS, av.CLASSICAL_GRAHAS + ("ascendant",))

    def test_every_table_keyed_by_all_contributors(self):
        for p, rows in av.BENEFIC_PLACES.items():
            self.assertEqual(tuple(rows), av.CONTRIBUTORS, p)

    def test_houses_in_range_sorted_and_distinct(self):
        for p, rows in av.BENEFIC_PLACES.items():
            for c, houses in rows.items():
                self.assertTrue(all(1 <= h <= 12 for h in houses), (p, c))
                self.assertEqual(len(set(houses)), len(houses), (p, c))
                self.assertEqual(list(houses), sorted(houses), (p, c))

    def test_bav_totals_match_classical_published_values(self):
        self.assertEqual(av.BAV_TOTALS, {
            "sun": 48, "moon": 49, "mars": 39, "mercury": 54,
            "jupiter": 56, "venus": 52, "saturn": 39,
        })
        self.assertEqual(av.BAV_TOTALS, av.EXPECTED_BAV_TOTALS)

    def test_sav_grand_total_is_337(self):
        self.assertEqual(sum(av.BAV_TOTALS.values()), 337)
        self.assertEqual(av.SAV_TOTAL, 337)


class TestBavMechanic(unittest.TestCase):
    def test_all_in_aries_places_by_house_minus_one(self):
        # With every contributor at Aries (base 0), benefic house h lands in
        # sign h-1, so BAV_P[k] == number of contributors listing house (k+1).
        signs = all_in(ARI)
        for p in av.CLASSICAL_GRAHAS:
            bav = av.bhinnashtakavarga(p, signs)
            for k in range(12):
                expected = sum(1 for c in av.CONTRIBUTORS
                               if (k + 1) in av.BENEFIC_PLACES[p][c])
                self.assertEqual(bav[k], expected, (p, k))

    def test_shifting_all_contributors_rotates_bav(self):
        # Ashtakavarga is rotationally equivariant: moving every contributor
        # forward by d signs rotates each BAV forward by d.
        base = all_in(ARI)
        for d in range(12):
            shifted = {c: (s + d) % 12 for c, s in base.items()}
            for p in av.CLASSICAL_GRAHAS:
                self.assertEqual(
                    av.bhinnashtakavarga(p, shifted),
                    rot(av.bhinnashtakavarga(p, base), d),
                    (p, d),
                )

    def test_shifting_all_contributors_rotates_sav(self):
        base = all_in(ARI)
        base_sav = av.sarvashtakavarga(base)
        for d in range(12):
            shifted = {c: (s + d) % 12 for c, s in base.items()}
            self.assertEqual(av.sarvashtakavarga(shifted), rot(base_sav, d), d)

    def test_single_contributor_offset_example(self):
        # Isolate one contributor's effect: put Venus in Gemini (2) and everyone
        # else in a sign whose benefic places we can subtract. Simplest: verify
        # the raw offset formula for Venus in Sun's BAV. Venus benefic places for
        # Sun are (6, 7, 12); from Gemini (idx 2) they land in idx (2+5)=7,
        # (2+6)=8, (2+11)=13%12=1.
        self.assertEqual(av.benefic_places("sun", "venus"), (6, 7, 12))
        landing = {(2 + h - 1) % 12 for h in (6, 7, 12)}
        self.assertEqual(landing, {7, 8, 1})


class TestTotalsInvariantProperty(unittest.TestCase):
    def test_bav_totals_hold_for_arbitrary_configs(self):
        rng = random.Random(20260819)
        for _ in range(500):
            signs = random_config(rng)
            for p in av.CLASSICAL_GRAHAS:
                bav = av.bhinnashtakavarga(p, signs)
                self.assertEqual(len(bav), 12)
                self.assertTrue(all(0 <= v <= 8 for v in bav), (p, bav))
                self.assertEqual(sum(bav), av.BAV_TOTALS[p], (p, signs))

    def test_sav_total_is_always_337(self):
        rng = random.Random(999)
        for _ in range(500):
            signs = random_config(rng)
            sav = av.sarvashtakavarga(signs)
            self.assertEqual(len(sav), 12)
            self.assertTrue(all(0 <= v <= 56 for v in sav))
            self.assertEqual(sum(sav), 337, signs)

    def test_sav_equals_elementwise_sum_of_bavs(self):
        rng = random.Random(7)
        for _ in range(100):
            signs = random_config(rng)
            bavs = av.all_bhinna(signs)
            expected = tuple(sum(bavs[p][k] for p in av.CLASSICAL_GRAHAS) for k in range(12))
            self.assertEqual(av.sarvashtakavarga(signs), expected, signs)


class TestAccessors(unittest.TestCase):
    def setUp(self):
        # A realistic spread of contributors across distinct signs.
        self.signs = {
            "sun": CAP, "moon": TAU, "mars": LEO, "mercury": SAG,
            "jupiter": LIB, "venus": AQU, "saturn": AQU, "ascendant": CAN,
        }

    def test_all_bhinna_matches_individual(self):
        allb = av.all_bhinna(self.signs)
        self.assertEqual(set(allb), set(av.CLASSICAL_GRAHAS))
        for p in av.CLASSICAL_GRAHAS:
            self.assertEqual(allb[p], av.bhinnashtakavarga(p, self.signs))

    def test_bindus_in_sign_matches_array(self):
        for p in av.CLASSICAL_GRAHAS:
            bav = av.bhinnashtakavarga(p, self.signs)
            for k in range(12):
                self.assertEqual(av.bindus_in_sign(p, k, self.signs), bav[k], (p, k))

    def test_sav_in_sign_matches_array(self):
        sav = av.sarvashtakavarga(self.signs)
        for k in range(12):
            self.assertEqual(av.sav_in_sign(k, self.signs), sav[k], k)

    def test_sign_index_wraps(self):
        p = "jupiter"
        bav = av.bhinnashtakavarga(p, self.signs)
        self.assertEqual(av.bindus_in_sign(p, 12, self.signs), bav[0])
        self.assertEqual(av.bindus_in_sign(p, -1, self.signs), bav[11])

    def test_benefic_places_accessor(self):
        self.assertEqual(av.benefic_places("saturn", "ascendant"), (1, 3, 4, 6, 10, 11))
        self.assertEqual(av.benefic_places("Sun", "Moon"), (3, 6, 10, 11))  # case-insensitive


class TestValidationAndRefusal(unittest.TestCase):
    def test_missing_contributor_raises_and_names_it(self):
        signs = all_in(ARI)
        del signs["venus"]
        with self.assertRaises(ValueError) as ctx:
            av.bhinnashtakavarga("sun", signs)
        self.assertIn("venus", str(ctx.exception))

    def test_missing_ascendant_raises(self):
        signs = {c: 0 for c in av.CLASSICAL_GRAHAS}  # no ascendant
        with self.assertRaises(ValueError) as ctx:
            av.sarvashtakavarga(signs)
        self.assertIn("ascendant", str(ctx.exception))

    def test_missing_contributor_message_mentions_no_fabrication(self):
        signs = all_in(ARI)
        del signs["mercury"]
        with self.assertRaises(ValueError) as ctx:
            av.all_bhinna(signs)
        self.assertIn("fabricate", str(ctx.exception).lower())

    def test_node_or_unknown_planet_has_no_bav(self):
        signs = all_in(ARI)
        for bad in ("rahu", "ketu", "ascendant", "pluto"):
            with self.assertRaises(ValueError):
                av.bhinnashtakavarga(bad, signs)

    def test_unknown_contributor_in_accessor_raises(self):
        with self.assertRaises(ValueError):
            av.benefic_places("sun", "rahu")

    def test_unknown_planet_in_accessor_raises(self):
        with self.assertRaises(ValueError):
            av.benefic_places("rahu", "sun")


class TestPurity(unittest.TestCase):
    def test_does_not_mutate_input(self):
        signs = all_in(LEO)
        snapshot = dict(signs)
        av.all_bhinna(signs)
        av.sarvashtakavarga(signs)
        self.assertEqual(signs, snapshot)

    def test_deterministic(self):
        signs = {
            "sun": 5, "moon": 9, "mars": 0, "mercury": 5,
            "jupiter": 3, "venus": 11, "saturn": 6, "ascendant": 2,
        }
        self.assertEqual(av.sarvashtakavarga(signs), av.sarvashtakavarga(dict(signs)))
        self.assertEqual(av.all_bhinna(signs), av.all_bhinna(dict(signs)))


class TestWithVedicMath(unittest.TestCase):
    def test_from_longitudes_via_sign_index(self):
        # Build contributor signs the way the service will: from longitudes.
        lon = {
            "sun": 285.0, "moon": 42.0, "mars": 133.0, "mercury": 268.0,
            "jupiter": 194.0, "venus": 310.0, "saturn": 305.0, "ascendant": 100.0,
        }
        signs = {b: vm.sign_index(v) for b, v in lon.items()}
        for p in av.CLASSICAL_GRAHAS:
            self.assertEqual(sum(av.bhinnashtakavarga(p, signs)), av.BAV_TOTALS[p], p)
        self.assertEqual(sum(av.sarvashtakavarga(signs)), 337)


class TestConventions(unittest.TestCase):
    def test_shape_and_caveats(self):
        c = av.conventions()
        self.assertEqual(c["system"], "parashari_ashtakavarga")
        self.assertEqual(c["sav_total"], 337)
        self.assertEqual(c["bav_totals"], dict(av.BAV_TOTALS))
        self.assertEqual(c["subjects"], list(av.CLASSICAL_GRAHAS))
        self.assertEqual(c["contributors"], list(av.CONTRIBUTORS))
        self.assertIn("shodhana", c["scope"].lower())
        self.assertIn("pending", c["verification"].lower())
        self.assertIn("cross-check", c["verification"].lower())


if __name__ == "__main__":
    unittest.main()
