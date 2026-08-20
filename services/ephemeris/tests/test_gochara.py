"""
Pure, offline tests for the Gochara (transits) engine (astrova_ephemeris.gochara).

No Swiss Ephemeris, no data files — just the deterministic whole-sign transit
geometry, the classical verdict/Vedha tables, and the Ashtakavarga transit
strength. Run via `python tests/run_tests.py` or
`python -m unittest tests.test_gochara`.
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import gochara as g
from astrova_ephemeris import ashtakavarga as av
from astrova_ephemeris import vedic_math as vm

ARI, TAU, GEM, CAN, LEO, VIR, LIB, SCO, SAG, CAP, AQU, PIS = range(12)


class TestImportAnchors(unittest.TestCase):
    def test_subjects_are_seven_classical_grahas(self):
        self.assertEqual(g.GOCHARA_GRAHAS,
                         ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"))
        self.assertEqual(tuple(g.GOCHARA_BENEFIC_HOUSES), g.GOCHARA_GRAHAS)

    def test_favorable_houses_in_range_sorted_distinct(self):
        for p, houses in g.GOCHARA_BENEFIC_HOUSES.items():
            self.assertTrue(all(1 <= h <= 12 for h in houses), p)
            self.assertEqual(len(set(houses)), len(houses), p)
            self.assertEqual(list(houses), sorted(houses), p)

    def test_vedha_table_locked_to_favorable_houses(self):
        self.assertEqual(tuple(g.VEDHA_HOUSES), g.GOCHARA_GRAHAS)
        for p, vmap in g.VEDHA_HOUSES.items():
            self.assertEqual(tuple(sorted(vmap)), g.GOCHARA_BENEFIC_HOUSES[p], p)
            for fav, ved in vmap.items():
                self.assertTrue(1 <= ved <= 12, (p, fav))
                self.assertNotEqual(ved, fav, (p, fav))

    def test_exception_pairs(self):
        self.assertIn(frozenset({"sun", "saturn"}), g.VEDHA_EXCEPTION_PAIRS)
        self.assertIn(frozenset({"moon", "mercury"}), g.VEDHA_EXCEPTION_PAIRS)


class TestTransitHouseMechanic(unittest.TestCase):
    def test_same_sign_is_first_house(self):
        for s in range(12):
            self.assertEqual(g.transit_house(s, s), 1)

    def test_known_offsets(self):
        self.assertEqual(g.transit_house(ARI, ARI), 1)
        self.assertEqual(g.transit_house(ARI, TAU), 2)
        self.assertEqual(g.transit_house(ARI, CAP), 10)
        self.assertEqual(g.transit_house(PIS, ARI), 2)   # wrap
        self.assertEqual(g.transit_house(LEO, CAN), 12)

    def test_all_signs_map_to_each_house_once(self):
        for ref in range(12):
            houses = {g.transit_house(ref, t) for t in range(12)}
            self.assertEqual(houses, set(range(1, 13)), ref)

    def test_from_longitudes(self):
        # degree within the sign is irrelevant
        self.assertEqual(g.transit_house_from_longitudes(5.0, 65.0),
                         g.transit_house(vm.sign_index(5.0), vm.sign_index(65.0)))
        self.assertEqual(g.transit_house_from_longitudes(0.0, 300.0), 11)


class TestFavorableVerdict(unittest.TestCase):
    def test_spot_check_favorable_and_not(self):
        # Saturn favorable in 3,6,11 from Moon.
        self.assertTrue(g.is_favorable_house("saturn", 3))
        self.assertTrue(g.is_favorable_house("saturn", 11))
        self.assertFalse(g.is_favorable_house("saturn", 1))
        # Jupiter favorable in 2,5,7,9,11.
        self.assertTrue(g.is_favorable_house("jupiter", 9))
        self.assertFalse(g.is_favorable_house("jupiter", 1))
        # Sun favorable in 3,6,10,11.
        self.assertTrue(g.is_favorable_house("sun", 10))
        self.assertFalse(g.is_favorable_house("sun", 2))

    def test_gochara_result_structure_and_flag(self):
        r = g.gochara_result("saturn", ARI, GEM)   # 3rd from Moon => favorable
        self.assertEqual(r["planet"], "saturn")
        self.assertEqual(r["house_from_moon"], 3)
        self.assertTrue(r["favorable"])
        r2 = g.gochara_result("saturn", ARI, ARI)  # 1st => not favorable
        self.assertEqual(r2["house_from_moon"], 1)
        self.assertFalse(r2["favorable"])

    def test_favorable_matches_table_for_all_planets(self):
        for p in g.GOCHARA_GRAHAS:
            for moon in range(12):
                for transit in range(12):
                    r = g.gochara_result(p, moon, transit)
                    self.assertEqual(
                        r["favorable"],
                        r["house_from_moon"] in g.GOCHARA_BENEFIC_HOUSES[p],
                        (p, moon, transit),
                    )

    def test_house_wraps_in_is_favorable(self):
        self.assertEqual(g.is_favorable_house("saturn", 15), g.is_favorable_house("saturn", 3))


class TestNodesAndUnknown(unittest.TestCase):
    def test_nodes_have_no_verdict(self):
        for node in ("rahu", "ketu"):
            with self.assertRaises(ValueError) as ctx:
                g.gochara_result(node, ARI, LEO)
            self.assertIn("disputed", str(ctx.exception).lower())

    def test_nodes_transit_house_still_works(self):
        # the pure geometry applies to any body
        self.assertEqual(g.transit_house(ARI, LEO), 5)

    def test_unknown_planet_raises(self):
        with self.assertRaises(ValueError):
            g.gochara_result("pluto", ARI, LEO)
        with self.assertRaises(ValueError):
            g.favorable_houses("pluto")


class TestVedha(unittest.TestCase):
    def test_obstruction_by_non_excepted_body(self):
        # Moon Aries: Saturn transit Gemini (3rd, favorable), vedha house 12 = Pisces.
        # Mars in Pisces obstructs (not an excepted pair).
        res = g.vedha_obstructed("saturn", ARI, {"saturn": GEM, "mars": PIS})
        self.assertEqual(res["vedha_house"], 12)
        self.assertTrue(res["obstructed"])
        self.assertEqual(res["obstructing_bodies"], ["mars"])

    def test_excepted_pair_does_not_obstruct(self):
        # Sun in the vedha sign does NOT obstruct Saturn (sun<->saturn exception).
        res = g.vedha_obstructed("saturn", ARI, {"saturn": GEM, "sun": PIS})
        self.assertFalse(res["obstructed"])
        self.assertEqual(res["obstructing_bodies"], [])
        # Mercury does NOT obstruct Moon and vice versa.
        # Moon favorable house 1 has vedha 5. Moon in Aries(0) => 1st. 5th = Leo.
        res2 = g.vedha_obstructed("moon", ARI, {"moon": ARI, "mercury": LEO})
        self.assertFalse(res2["obstructed"])

    def test_non_favorable_house_has_no_vedha(self):
        # Saturn in Taurus from Moon Aries = 2nd house (not in Saturn's table).
        res = g.vedha_obstructed("saturn", ARI, {"saturn": TAU, "mars": ARI})
        self.assertIsNone(res["vedha_house"])
        self.assertFalse(res["obstructed"])

    def test_multiple_obstructing_bodies_sorted(self):
        res = g.vedha_obstructed("saturn", ARI, {"saturn": GEM, "mars": PIS, "jupiter": PIS})
        self.assertTrue(res["obstructed"])
        self.assertEqual(res["obstructing_bodies"], ["jupiter", "mars"])

    def test_planet_must_be_present(self):
        with self.assertRaises(ValueError):
            g.vedha_obstructed("saturn", ARI, {"mars": PIS})

    def test_vedha_house_for(self):
        self.assertEqual(g.vedha_house_for("saturn", 3), 12)
        self.assertEqual(g.vedha_house_for("sun", 11), 5)
        self.assertIsNone(g.vedha_house_for("saturn", 2))  # not a favorable house


class TestAshtakavargaTransitStrength(unittest.TestCase):
    def setUp(self):
        signs = {c: 0 for c in av.CONTRIBUTORS}       # all contributors in Aries
        self.saturn_bav = av.bhinnashtakavarga("saturn", signs)

    def test_bindus_indexing_matches_array(self):
        for k in range(12):
            self.assertEqual(g.transit_ashtakavarga_bindus(self.saturn_bav, k),
                             self.saturn_bav[k], k)

    def test_classification_thresholds(self):
        strong = g.ashtakavarga_transit_strength([8] * 12, 0)
        weak = g.ashtakavarga_transit_strength([1] * 12, 0)
        neutral = g.ashtakavarga_transit_strength([4] * 12, 0)
        self.assertEqual(strong["classification"], "strong")
        self.assertEqual(weak["classification"], "weak")
        self.assertEqual(neutral["classification"], "neutral")
        self.assertEqual(neutral["threshold"], g.AV_TRANSIT_THRESHOLD)

    def test_custom_threshold(self):
        r = g.ashtakavarga_transit_strength([5] * 12, 0, threshold=6)
        self.assertEqual(r["classification"], "weak")
        self.assertEqual(r["bindus"], 5)

    def test_wrong_length_raises(self):
        with self.assertRaises(ValueError):
            g.transit_ashtakavarga_bindus([1, 2, 3], 0)

    def test_sign_wraps(self):
        self.assertEqual(g.transit_ashtakavarga_bindus(self.saturn_bav, 12),
                         self.saturn_bav[0])


class TestConventions(unittest.TestCase):
    def test_shape_and_caveats(self):
        c = g.conventions()
        self.assertEqual(c["system"], "parashari_gochara")
        self.assertEqual(c["subjects"], list(g.GOCHARA_GRAHAS))
        self.assertIn("pending", c["verification"].lower())
        self.assertIn("cross-check", c["verification"].lower())
        self.assertIn("vedha", c)
        self.assertIn("disputed", c["nodes"].lower())
        self.assertEqual(c["ashtakavarga_transit"]["threshold"], g.AV_TRANSIT_THRESHOLD)


if __name__ == "__main__":
    unittest.main()
