"""
Tests for the planetary dignities & relationships engine (pure, offline).

No Swiss Ephemeris needed — this is deterministic degree/sign arithmetic. Covers
exaltation/debilitation, own signs (derived from RASHIS), moolatrikona ranges,
the directed naisargika table (incl. the Moon<->Mercury asymmetry), temporal
(tatkalika) relationships, the five-fold (panchadha) compound, dignity_at
precedence, and the deliberate refusal to fabricate nodal dignities.
"""
from __future__ import annotations

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import dignities as d
from astrova_ephemeris import vedic_math as vm

# 0-based sign indices for readability.
ARI, TAU, GEM, CAN, LEO, VIR, LIB, SCO, SAG, CAP, AQU, PIS = range(12)


def lon_of(sign_index: int, degree: float) -> float:
    """Sidereal longitude at `degree` within a 0-based sign."""
    return sign_index * 30.0 + degree


class TestExaltationDebilitation(unittest.TestCase):
    def test_exaltation_signs_and_deep_degrees(self):
        self.assertEqual(d.EXALTATION["sun"], (ARI, 10.0))
        self.assertEqual(d.EXALTATION["moon"], (TAU, 3.0))
        self.assertEqual(d.EXALTATION["mars"], (CAP, 28.0))
        self.assertEqual(d.EXALTATION["mercury"], (VIR, 15.0))
        self.assertEqual(d.EXALTATION["jupiter"], (CAN, 5.0))
        self.assertEqual(d.EXALTATION["venus"], (PIS, 27.0))
        self.assertEqual(d.EXALTATION["saturn"], (LIB, 20.0))

    def test_debilitation_is_opposite_sign_same_degree(self):
        for p in d.CLASSICAL_GRAHAS:
            ex_sign, ex_deg = d.EXALTATION[p]
            de_sign, de_deg = d.DEBILITATION[p]
            self.assertEqual(de_sign, (ex_sign + 6) % 12, p)
            self.assertEqual(de_deg, ex_deg, p)

    def test_exalted_and_debilitated_labels(self):
        self.assertEqual(d.dignity_at("sun", lon_of(ARI, 5))["dignity"], "exalted")
        self.assertEqual(d.dignity_at("sun", lon_of(LIB, 10))["dignity"], "debilitated")
        self.assertEqual(d.dignity_at("mars", lon_of(CAP, 28))["dignity"], "exalted")
        self.assertEqual(d.dignity_at("mars", lon_of(CAN, 2))["dignity"], "debilitated")
        self.assertEqual(d.dignity_at("jupiter", lon_of(CAN, 5))["dignity"], "exalted")
        self.assertEqual(d.dignity_at("jupiter", lon_of(CAP, 5))["dignity"], "debilitated")
        self.assertEqual(d.dignity_at("venus", lon_of(PIS, 27))["dignity"], "exalted")
        self.assertEqual(d.dignity_at("venus", lon_of(VIR, 27))["dignity"], "debilitated")
        self.assertEqual(d.dignity_at("saturn", lon_of(LIB, 20))["dignity"], "exalted")
        self.assertEqual(d.dignity_at("saturn", lon_of(ARI, 20))["dignity"], "debilitated")

    def test_exaltation_applies_across_whole_sign_not_just_deep_degree(self):
        # A planet anywhere in its exaltation sign is exalted (deep degree is the max).
        for deg in (0.0, 3.0, 15.0, 29.999):
            self.assertEqual(d.dignity_at("sun", lon_of(ARI, deg))["dignity"], "exalted")

    def test_result_reports_deep_degrees(self):
        r = d.dignity_at("saturn", lon_of(LIB, 20))
        self.assertEqual(r["deep_exaltation_degree"], 20.0)
        self.assertEqual(r["deep_debilitation_degree"], 20.0)


class TestOwnSigns(unittest.TestCase):
    def test_own_signs_match_classical_assignment(self):
        self.assertEqual(d.OWN_SIGNS["sun"], frozenset({LEO}))
        self.assertEqual(d.OWN_SIGNS["moon"], frozenset({CAN}))
        self.assertEqual(d.OWN_SIGNS["mars"], frozenset({ARI, SCO}))
        self.assertEqual(d.OWN_SIGNS["mercury"], frozenset({GEM, VIR}))
        self.assertEqual(d.OWN_SIGNS["jupiter"], frozenset({SAG, PIS}))
        self.assertEqual(d.OWN_SIGNS["venus"], frozenset({TAU, LIB}))
        self.assertEqual(d.OWN_SIGNS["saturn"], frozenset({CAP, AQU}))

    def test_own_signs_are_derived_from_rashi_lords(self):
        # Independent re-derivation straight from vedic_math.RASHIS.
        expected = {g: set() for g in d.CLASSICAL_GRAHAS}
        for idx, row in enumerate(vm.RASHIS):
            expected[row[3]].add(idx)
        for g in d.CLASSICAL_GRAHAS:
            self.assertEqual(d.OWN_SIGNS[g], frozenset(expected[g]), g)

    def test_own_sign_label(self):
        self.assertEqual(d.dignity_at("sun", lon_of(LEO, 25))["dignity"], "own_sign")
        self.assertEqual(d.dignity_at("mars", lon_of(SCO, 10))["dignity"], "own_sign")
        self.assertEqual(d.dignity_at("jupiter", lon_of(PIS, 10))["dignity"], "own_sign")


class TestMoolatrikona(unittest.TestCase):
    def test_moolatrikona_signs(self):
        self.assertEqual(d.MOOLATRIKONA["sun"][0], LEO)
        self.assertEqual(d.MOOLATRIKONA["moon"][0], TAU)
        self.assertEqual(d.MOOLATRIKONA["mars"][0], ARI)
        self.assertEqual(d.MOOLATRIKONA["mercury"][0], VIR)
        self.assertEqual(d.MOOLATRIKONA["jupiter"][0], SAG)
        self.assertEqual(d.MOOLATRIKONA["venus"][0], LIB)
        self.assertEqual(d.MOOLATRIKONA["saturn"][0], AQU)

    def test_moolatrikona_then_own_within_same_sign(self):
        # Sun: Leo 0-20 moolatrikona, 20-30 own.
        self.assertEqual(d.dignity_at("sun", lon_of(LEO, 0))["dignity"], "moolatrikona")
        self.assertEqual(d.dignity_at("sun", lon_of(LEO, 19.999))["dignity"], "moolatrikona")
        self.assertEqual(d.dignity_at("sun", lon_of(LEO, 20))["dignity"], "own_sign")
        # Jupiter: Sagittarius 0-10 MT, else own.
        self.assertEqual(d.dignity_at("jupiter", lon_of(SAG, 9.9))["dignity"], "moolatrikona")
        self.assertEqual(d.dignity_at("jupiter", lon_of(SAG, 10))["dignity"], "own_sign")
        # Saturn: Aquarius 0-20 MT, else own.
        self.assertEqual(d.dignity_at("saturn", lon_of(AQU, 0))["dignity"], "moolatrikona")
        self.assertEqual(d.dignity_at("saturn", lon_of(AQU, 25))["dignity"], "own_sign")
        # Venus: Libra 0-15 MT, else own.
        self.assertEqual(d.dignity_at("venus", lon_of(LIB, 14.9))["dignity"], "moolatrikona")
        self.assertEqual(d.dignity_at("venus", lon_of(LIB, 15))["dignity"], "own_sign")

    def test_range_is_half_open(self):
        sign, start, end = d.MOOLATRIKONA["mars"]      # Aries 0-12
        self.assertEqual(d.dignity_at("mars", lon_of(sign, start))["dignity"], "moolatrikona")
        self.assertEqual(d.dignity_at("mars", lon_of(sign, end))["dignity"], "own_sign")

    def test_mercury_virgo_is_exalted_by_precedence(self):
        # Virgo is Mercury's exaltation sign AND own/MT sign; exaltation wins.
        self.assertEqual(d.dignity_at("mercury", lon_of(VIR, 18))["dignity"], "exalted")
        # Mercury's other own sign (Gemini) is plain own.
        self.assertEqual(d.dignity_at("mercury", lon_of(GEM, 10))["dignity"], "own_sign")

    def test_moon_taurus_is_exalted_by_precedence(self):
        # Taurus is the Moon's exaltation sign AND moolatrikona; exaltation wins.
        self.assertEqual(d.dignity_at("moon", lon_of(TAU, 15))["dignity"], "exalted")


class TestRelationalSignLabels(unittest.TestCase):
    def test_friendly_neutral_inimical_signs(self):
        # Sun in Cancer (lord Moon; Sun->Moon friend) -> friendly.
        self.assertEqual(d.dignity_at("sun", lon_of(CAN, 15))["dignity"], "friendly_sign")
        # Sun in Gemini (lord Mercury; Sun->Mercury neutral) -> neutral.
        self.assertEqual(d.dignity_at("sun", lon_of(GEM, 15))["dignity"], "neutral_sign")
        # Sun in Capricorn (lord Saturn; Sun->Saturn enemy) -> inimical.
        self.assertEqual(d.dignity_at("sun", lon_of(CAP, 15))["dignity"], "inimical_sign")

    def test_relation_to_sign_lord_reported_only_for_relational(self):
        r = d.dignity_at("sun", lon_of(CAP, 15))
        self.assertEqual(r["relation_to_sign_lord"], "enemy")
        self.assertNotIn("relation_to_sign_lord", d.dignity_at("sun", lon_of(ARI, 5)))


class TestNaisargika(unittest.TestCase):
    def test_full_table(self):
        expected = {
            "sun":     {"moon": "friend", "mars": "friend", "jupiter": "friend",
                        "venus": "enemy", "saturn": "enemy", "mercury": "neutral"},
            "moon":    {"sun": "friend", "mercury": "friend",
                        "mars": "neutral", "jupiter": "neutral", "venus": "neutral", "saturn": "neutral"},
            "mars":    {"sun": "friend", "moon": "friend", "jupiter": "friend",
                        "mercury": "enemy", "venus": "neutral", "saturn": "neutral"},
            "mercury": {"sun": "friend", "venus": "friend", "moon": "enemy",
                        "mars": "neutral", "jupiter": "neutral", "saturn": "neutral"},
            "jupiter": {"sun": "friend", "moon": "friend", "mars": "friend",
                        "mercury": "enemy", "venus": "enemy", "saturn": "neutral"},
            "venus":   {"mercury": "friend", "saturn": "friend", "sun": "enemy", "moon": "enemy",
                        "mars": "neutral", "jupiter": "neutral"},
            "saturn":  {"mercury": "friend", "venus": "friend",
                        "sun": "enemy", "moon": "enemy", "mars": "enemy", "jupiter": "neutral"},
        }
        for p, table in expected.items():
            for other, rel in table.items():
                self.assertEqual(d.naisargika_relation(p, other), rel, f"{p}->{other}")

    def test_asymmetry_moon_mercury(self):
        self.assertEqual(d.naisargika_relation("moon", "mercury"), "friend")
        self.assertEqual(d.naisargika_relation("mercury", "moon"), "enemy")

    def test_asymmetry_sun_mercury(self):
        self.assertEqual(d.naisargika_relation("sun", "mercury"), "neutral")
        self.assertEqual(d.naisargika_relation("mercury", "sun"), "friend")

    def test_partition_and_self_exclusion(self):
        for p in d.CLASSICAL_GRAHAS:
            others = [g for g in d.CLASSICAL_GRAHAS if g != p]
            rels = [d.naisargika_relation(p, o) for o in others]
            self.assertEqual(len(rels), 6)
            self.assertTrue(all(r in ("friend", "neutral", "enemy") for r in rels))

    def test_same_planet_rejected(self):
        with self.assertRaises(ValueError):
            d.naisargika_relation("sun", "sun")


class TestTemporal(unittest.TestCase):
    def test_friend_and_enemy_houses(self):
        # From Aries: 2nd(Tau),3rd(Gem),4th(Can),10th(Cap),11th(Aqu),12th(Pis) friend.
        for s in (TAU, GEM, CAN, CAP, AQU, PIS):
            self.assertEqual(d.temporal_relation(ARI, s), "friend", s)
        # 1st(Ari),5th(Leo),6th(Vir),7th(Lib),8th(Sco),9th(Sag) enemy.
        for s in (ARI, LEO, VIR, LIB, SCO, SAG):
            self.assertEqual(d.temporal_relation(ARI, s), "enemy", s)

    def test_same_sign_is_enemy(self):
        for s in range(12):
            self.assertEqual(d.temporal_relation(s, s), "enemy", s)

    def test_temporal_is_mutual(self):
        for a in range(12):
            for b in range(12):
                self.assertEqual(d.temporal_relation(a, b), d.temporal_relation(b, a), (a, b))

    def test_houses_between_inclusive(self):
        self.assertEqual(d.houses_between(ARI, ARI), 1)
        self.assertEqual(d.houses_between(ARI, TAU), 2)
        self.assertEqual(d.houses_between(CAP, ARI), 4)   # Cap->Ari is 4th


class TestCompound(unittest.TestCase):
    def test_five_fold_labels(self):
        # Sun/Moon natural friend.
        self.assertEqual(d.compound_relation("sun", "moon", ARI, TAU)["relation"], "great_friend")  # +friend/+friend
        self.assertEqual(d.compound_relation("sun", "moon", ARI, ARI)["relation"], "neutral")        # friend/enemy
        # Sun/Saturn natural enemy.
        self.assertEqual(d.compound_relation("sun", "saturn", ARI, ARI)["relation"], "great_enemy")  # enemy/enemy
        self.assertEqual(d.compound_relation("sun", "saturn", ARI, GEM)["relation"], "neutral")       # enemy/friend
        # Sun/Mercury natural neutral.
        self.assertEqual(d.compound_relation("sun", "mercury", ARI, ARI)["relation"], "enemy")         # neutral/enemy
        self.assertEqual(d.compound_relation("sun", "mercury", ARI, TAU)["relation"], "friend")        # neutral/friend

    def test_score_matches_label(self):
        r = d.compound_relation("sun", "moon", ARI, TAU)
        self.assertEqual(r["natural"], "friend")
        self.assertEqual(r["temporal"], "friend")
        self.assertEqual(r["score"], 2)

    def test_same_planet_rejected(self):
        with self.assertRaises(ValueError):
            d.compound_relation("mars", "mars", ARI, TAU)


class TestNodesRejected(unittest.TestCase):
    def test_dignity_at_rejects_nodes(self):
        for node in ("rahu", "ketu", "RAHU", "Ketu"):
            with self.assertRaises(ValueError):
                d.dignity_at(node, 50.0)

    def test_relations_reject_nodes(self):
        with self.assertRaises(ValueError):
            d.naisargika_relation("rahu", "sun")
        with self.assertRaises(ValueError):
            d.naisargika_relation("sun", "ketu")
        with self.assertRaises(ValueError):
            d.compound_relation("rahu", "sun", ARI, TAU)

    def test_unknown_body_rejected(self):
        with self.assertRaises(ValueError):
            d.dignity_at("pluto", 10.0)


class TestImportAnchors(unittest.TestCase):
    def test_constants_present_and_typed(self):
        self.assertEqual(len(d.CLASSICAL_GRAHAS), 7)
        self.assertNotIn("rahu", d.CLASSICAL_GRAHAS)
        self.assertEqual(d.TEMPORAL_FRIEND_HOUSES, frozenset({2, 3, 4, 10, 11, 12}))
        self.assertEqual(d.PANCHADHA_LABELS[2], "great_friend")
        self.assertEqual(d.PANCHADHA_LABELS[-2], "great_enemy")

    def test_moolatrikona_sign_is_own_except_moon(self):
        for p in d.CLASSICAL_GRAHAS:
            if p == "moon":
                self.assertEqual(d.MOOLATRIKONA[p][0], d.EXALTATION[p][0])
            else:
                self.assertIn(d.MOOLATRIKONA[p][0], d.OWN_SIGNS[p], p)


class TestPropertySweep(unittest.TestCase):
    def test_every_placement_yields_a_valid_dignity(self):
        valid = {"exalted", "debilitated", "moolatrikona", "own_sign",
                 "friendly_sign", "neutral_sign", "inimical_sign"}
        for p in d.CLASSICAL_GRAHAS:
            for whole in range(12):
                for frac in (0.0, 7.5, 15.0, 29.5):
                    r = d.dignity_at(p, lon_of(whole, frac))
                    self.assertIn(r["dignity"], valid)
                    self.assertTrue(0.0 <= r["degree_in_sign"] < 30.0)
                    self.assertEqual(r["sign"], whole + 1)

    def test_each_planet_has_all_core_dignities_somewhere(self):
        # Sanity: over the zodiac each planet hits exalted/debilitated/own at least once.
        for p in d.CLASSICAL_GRAHAS:
            labels = {d.dignity_at(p, lon_of(s, 25))["dignity"] for s in range(12)}
            self.assertIn("exalted", labels, p)
            self.assertIn("debilitated", labels, p)


class TestConventions(unittest.TestCase):
    def test_conventions_shape_and_serializable(self):
        c = d.conventions()
        self.assertEqual(c["system"], "parashari_graha_bala_dignities")
        self.assertIn("seven classical", c["scope"])
        self.assertEqual(c["nodes"]["convention"], "out_of_scope")
        self.assertIn("expert review", c["nodes"]["note"])
        self.assertIn("undisputed", c["verification"])
        self.assertTrue(json.dumps(c))   # JSON-serializable

    def test_precedence_listed(self):
        self.assertEqual(
            d.conventions()["dignity_precedence"][:4],
            ["exalted", "debilitated", "moolatrikona", "own_sign"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
