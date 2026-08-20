"""
Offline tests for graha drishti (planetary aspects) — astrova_ephemeris.aspects.

Pure sign geometry: no Swiss Ephemeris, no chart needed. We assert the
undisputed classical rules concretely (full 7th aspect; Mars 4/8, Jupiter 5/9,
Saturn 3/10), the asymmetry of the special aspects, mutual-7th symmetry, the
explicit (disputed) node conventions, and a whole-zodiac property sweep.
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import aspects as A

# 0-based sign indices for readability
ARI, TAU, GEM, CAN, LEO, VIR, LIB, SCO, SAG, CAP, AQU, PIS = range(12)


class TestOffsetHelpers(unittest.TestCase):
    def test_nth_from_offset_inclusive(self):
        # offset 6 is the 7th sign (own sign counts as 1st)
        self.assertEqual(A.nth_from_offset(6), 7)
        self.assertEqual(A.nth_from_offset(0), 1)
        self.assertEqual(A.nth_from_offset(2), 3)
        self.assertEqual(A.nth_from_offset(9), 10)
        self.assertEqual(A.nth_from_offset(11), 12)

    def test_every_graha_casts_the_seventh(self):
        for g in A.GRAHAS:
            self.assertIn(A.FULL_ASPECT_OFFSET, A.aspect_offsets(g), g)

    def test_ordinary_planets_only_seventh(self):
        for g in ("sun", "moon", "mercury", "venus"):
            self.assertEqual(A.aspect_offsets(g), frozenset({6}), g)

    def test_mars_special(self):
        # 4th (offset 3), 7th (6), 8th (7)
        self.assertEqual(sorted(A.aspect_offsets("mars")), [3, 6, 7])
        self.assertEqual(sorted(A.nth_from_offset(o) for o in A.aspect_offsets("mars")), [4, 7, 8])

    def test_jupiter_special(self):
        self.assertEqual(sorted(A.aspect_offsets("jupiter")), [4, 6, 8])
        self.assertEqual(sorted(A.nth_from_offset(o) for o in A.aspect_offsets("jupiter")), [5, 7, 9])

    def test_saturn_special(self):
        self.assertEqual(sorted(A.aspect_offsets("saturn")), [2, 6, 9])
        self.assertEqual(sorted(A.nth_from_offset(o) for o in A.aspect_offsets("saturn")), [3, 7, 10])

    def test_case_insensitive(self):
        self.assertEqual(A.aspect_offsets("Mars"), A.aspect_offsets("mars"))
        self.assertEqual(A.aspect_offsets("SATURN"), A.aspect_offsets("saturn"))

    def test_non_graha_casts_nothing(self):
        for bad in ("ascendant", "midheaven", "chiron", "", "lagna"):
            self.assertEqual(A.aspect_offsets(bad), frozenset(), bad)
            self.assertEqual(A.signs_aspected_by(bad, 0), frozenset(), bad)
            self.assertFalse(A.casts_aspect(bad, 0, 6), bad)


class TestImportIntegrityAnchors(unittest.TestCase):
    """The undisputed classical rules must be exactly these values."""
    def test_classical_offsets_fixed(self):
        self.assertEqual(A.FULL_ASPECT_OFFSET, 6)          # 7th sign
        self.assertEqual(A.SPECIAL_ASPECT_OFFSETS["mars"], (3, 7))     # 4th, 8th
        self.assertEqual(A.SPECIAL_ASPECT_OFFSETS["jupiter"], (4, 8))  # 5th, 9th
        self.assertEqual(A.SPECIAL_ASPECT_OFFSETS["saturn"], (2, 9))   # 3rd, 10th


class TestFullSeventhAspect(unittest.TestCase):
    def test_seventh_sign_for_every_placement(self):
        for g in A.GRAHAS:
            for s in range(12):
                self.assertIn((s + 6) % 12, A.signs_aspected_by(g, s), (g, s))

    def test_seventh_aspect_is_mutual(self):
        # Two bodies 6 signs apart always aspect each other (all cast the 7th).
        for s in range(12):
            t = (s + 6) % 12
            self.assertTrue(A.casts_aspect("sun", s, t))
            self.assertTrue(A.casts_aspect("moon", t, s))

    def test_never_aspects_own_sign(self):
        for g in A.GRAHAS:
            for s in range(12):
                self.assertNotIn(s, A.signs_aspected_by(g, s), (g, s))


class TestSpecialAspectsConcrete(unittest.TestCase):
    def test_mars_in_aries(self):
        # Mars in Aries aspects 4th=Cancer, 7th=Libra, 8th=Scorpio.
        self.assertEqual(A.signs_aspected_by("mars", ARI), frozenset({CAN, LIB, SCO}))

    def test_jupiter_in_aries(self):
        # Jupiter in Aries aspects 5th=Leo, 7th=Libra, 9th=Sagittarius.
        self.assertEqual(A.signs_aspected_by("jupiter", ARI), frozenset({LEO, LIB, SAG}))

    def test_saturn_in_aries(self):
        # Saturn in Aries aspects 3rd=Gemini, 7th=Libra, 10th=Capricorn.
        self.assertEqual(A.signs_aspected_by("saturn", ARI), frozenset({GEM, LIB, CAP}))

    def test_saturn_wraps_zodiac(self):
        # Saturn in Aquarius: 3rd=Aries, 7th=Leo, 10th=Scorpio.
        self.assertEqual(A.signs_aspected_by("saturn", AQU), frozenset({ARI, LEO, SCO}))


class TestAsymmetry(unittest.TestCase):
    """Special aspects are one-way; only the 7th is inherently reciprocal."""
    def test_saturn_tenth_is_one_way(self):
        # Saturn in Aries aspects Capricorn (10th); a Sun in Capricorn does NOT
        # aspect Aries back ((Aries-Capricorn) = 4th, which only Mars casts).
        self.assertTrue(A.casts_aspect("saturn", ARI, CAP))
        self.assertFalse(A.casts_aspect("sun", CAP, ARI))

    def test_mars_fourth_is_one_way(self):
        # Mars in Aries aspects Cancer (4th); Moon in Cancer does not aspect Aries
        # ((Aries-Cancer) = 10th, only Saturn casts that).
        self.assertTrue(A.casts_aspect("mars", ARI, CAN))
        self.assertFalse(A.casts_aspect("moon", CAN, ARI))

    def test_jupiter_fifth_is_one_way(self):
        self.assertTrue(A.casts_aspect("jupiter", ARI, LEO))       # 5th
        self.assertFalse(A.casts_aspect("sun", LEO, ARI))          # 9th, only Jupiter


class TestHousesAspected(unittest.TestCase):
    def test_saturn_in_first_house(self):
        # Ascendant Aries, Saturn in Aries (1st house) -> aspects 3rd/7th/10th houses.
        self.assertEqual(A.houses_aspected_by("saturn", ARI, ARI), frozenset({3, 7, 10}))

    def test_mars_in_first_house(self):
        self.assertEqual(A.houses_aspected_by("mars", ARI, ARI), frozenset({4, 7, 8}))

    def test_jupiter_in_first_house(self):
        self.assertEqual(A.houses_aspected_by("jupiter", ARI, ARI), frozenset({5, 7, 9}))

    def test_ordinary_planet_aspects_only_seventh_house(self):
        self.assertEqual(A.houses_aspected_by("sun", ARI, ARI), frozenset({7}))

    def test_house_is_relative_to_ascendant(self):
        # Saturn in Aquarius with ascendant Cancer sits in the 8th; it should
        # then aspect the 10th, 2nd and 5th houses.
        self.assertEqual(A.houses_aspected_by("saturn", AQU, CAN), frozenset({2, 5, 10}))


class TestNodeConventions(unittest.TestCase):
    def test_default_is_seventh_only(self):
        self.assertEqual(A.DEFAULT_NODE_ASPECTS, "seventh_only")
        for n in A.NODES:
            self.assertEqual(A.aspect_offsets(n), frozenset({6}), n)

    def test_five_seven_nine(self):
        for n in A.NODES:
            offs = A.aspect_offsets(n, node_aspects="five_seven_nine")
            self.assertEqual(sorted(A.nth_from_offset(o) for o in offs), [5, 7, 9], n)

    def test_none_casts_nothing(self):
        for n in A.NODES:
            self.assertEqual(A.aspect_offsets(n, node_aspects="none"), frozenset(), n)

    def test_node_convention_does_not_touch_planets(self):
        # Switching the node convention must not change any non-node graha.
        for conv in ("seventh_only", "five_seven_nine", "none"):
            self.assertEqual(A.aspect_offsets("mars", node_aspects=conv), frozenset({3, 6, 7}))
            self.assertEqual(A.aspect_offsets("sun", node_aspects=conv), frozenset({6}))

    def test_conventions_unknown_node_raises(self):
        with self.assertRaises(KeyError):
            A.conventions(node_aspects="jaimini_rasi")


class TestAspectsBetween(unittest.TestCase):
    # The offline reference chart (build_valid_chart) sign indices.
    REF = {
        "ascendant": CAN, "sun": CAP, "moon": TAU, "mars": LEO,
        "jupiter": LIB, "saturn": AQU, "rahu": TAU, "ketu": SCO,
    }

    def _edges(self, **kw):
        return {(r["from"], r["to"], r["nth"]) for r in A.aspects_between(self.REF, **kw)}

    def test_expected_edges_present(self):
        e = self._edges()
        self.assertIn(("sun", "ascendant", 7), e)     # Sun aspects the Lagna
        self.assertIn(("mars", "saturn", 7), e)       # mutual 7th
        self.assertIn(("saturn", "mars", 7), e)
        self.assertIn(("jupiter", "saturn", 5), e)    # Jupiter's 5th
        self.assertIn(("saturn", "ketu", 10), e)      # Saturn's 10th
        self.assertIn(("mars", "ketu", 4), e)         # Mars's 4th
        self.assertIn(("rahu", "ketu", 7), e)         # nodes always oppose

    def test_ascendant_never_casts(self):
        for r in A.aspects_between(self.REF):
            self.assertNotEqual(r["from"], "ascendant", r)

    def test_special_flag(self):
        for r in A.aspects_between(self.REF):
            self.assertEqual(r["special"], r["nth"] != 7, r)

    def test_output_is_sorted_deterministic(self):
        out1 = A.aspects_between(self.REF)
        out2 = A.aspects_between(dict(reversed(list(self.REF.items()))))
        self.assertEqual(out1, out2)  # sort makes it independent of input order
        keys = [(r["from"], r["to"]) for r in out1]
        self.assertEqual(keys, sorted(keys))

    def test_node_convention_changes_rahu_edges(self):
        base = self._edges()
        wide = self._edges(node_aspects="five_seven_nine")
        # With 5/7/9, Rahu in Taurus additionally aspects Virgo(5th) & Capricorn(9th):
        # Capricorn holds the Sun -> new edge rahu->sun (9th).
        self.assertIn(("rahu", "sun", 9), wide)
        self.assertNotIn(("rahu", "sun", 9), base)

    def test_mutual_aspects(self):
        pairs = A.mutual_aspects(self.REF)
        self.assertIn(("mars", "saturn"), pairs)     # mutual 7th
        self.assertIn(("ketu", "moon"), pairs)        # 7th both ways
        self.assertIn(("ketu", "rahu"), pairs)
        # asymmetric edges must NOT show up as mutual
        self.assertNotIn(("jupiter", "saturn"), pairs)
        self.assertNotIn(("ketu", "saturn"), pairs)

    def test_bodies_aspecting_a_sign(self):
        # Who aspects Scorpio (where Ketu sits)? moon(7th), mars(4th), rahu(7th),
        # saturn(10th) — and NOT the ascendant (casts nothing).
        got = A.bodies_aspecting_sign(self.REF, SCO)
        self.assertEqual(set(got), {"moon", "mars", "rahu", "saturn"})
        self.assertNotIn("ascendant", got)


class TestPropertySweep(unittest.TestCase):
    def test_consistency_over_whole_zodiac(self):
        for conv in ("seventh_only", "five_seven_nine", "none"):
            for g in A.GRAHAS:
                offs = A.aspect_offsets(g, node_aspects=conv)
                for s in range(12):
                    aspected = A.signs_aspected_by(g, s, node_aspects=conv)
                    # one target per offset, all in range, none is the own sign
                    self.assertEqual(len(aspected), len(offs), (g, s, conv))
                    for x in aspected:
                        self.assertIn(x, range(12))
                        self.assertNotEqual(x, s)
                    for off in offs:
                        self.assertIn((s + off) % 12, aspected)
                    # casts_aspect agrees with the set for every target
                    for t in range(12):
                        self.assertEqual(
                            A.casts_aspect(g, s, t, node_aspects=conv),
                            t in aspected, (g, s, t, conv),
                        )

    def test_longitude_helper_matches_sign_helper(self):
        # signs_aspected_by_longitude must ignore the degree within the sign.
        for g in ("sun", "mars", "jupiter", "saturn"):
            for s in range(12):
                base = s * 30.0
                for frac in (0.0, 5.0, 15.0, 29.999):
                    self.assertEqual(
                        A.signs_aspected_by_longitude(g, base + frac),
                        A.signs_aspected_by(g, s), (g, s, frac),
                    )


class TestConventions(unittest.TestCase):
    def test_shape_and_caveats(self):
        c = A.conventions()
        self.assertEqual(c["system"], "parashari_graha_drishti")
        self.assertEqual(c["nodes"]["convention"], "seventh_only")
        self.assertIn("expert review", c["nodes"]["note"])
        self.assertIn("drishti-bala", c["scope"])
        self.assertIn("undisputed", c["verification"])
        self.assertEqual(c["special_aspects"]["saturn"], "3rd and 10th")

    def test_node_convention_reflected(self):
        c = A.conventions(node_aspects="five_seven_nine")
        self.assertEqual(c["nodes"]["aspects_nth"], [5, 7, 9])
        c2 = A.conventions(node_aspects="none")
        self.assertEqual(c2["nodes"]["aspects_nth"], "none")


if __name__ == "__main__":
    unittest.main()
