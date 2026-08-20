"""
Pure, offline tests for the yogas/doshas PATTERN detector.

No Swiss Ephemeris. Run with:  python -m unittest tests.test_yogas
Every asserted case is an UNDISPUTED structural fact or hand-derived from the
documented geometric rule; nothing self-certifies a disputed definition.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import yogas as y  # noqa: E402
from astrova_ephemeris import dignities as dg  # noqa: E402
from astrova_ephemeris import vedic_math as vm  # noqa: E402


class TestStructuralHelpers(unittest.TestCase):
    def test_sign_lord_matches_rashis(self):
        self.assertEqual([y.sign_lord(i) for i in range(12)],
                         [r[3] for r in vm.RASHIS])

    def test_sign_lord_wraps(self):
        self.assertEqual(y.sign_lord(12), y.sign_lord(0))

    def test_house_from_inclusive_wholesign(self):
        self.assertEqual(y.house_from(0, 0), 1)     # same sign = 1st
        self.assertEqual(y.house_from(0, 3), 4)     # 3 signs ahead = 4th
        self.assertEqual(y.house_from(3, 0), 10)    # wrap backwards
        self.assertEqual(y.house_from(0, 11), 12)

    def test_is_kendra(self):
        for h in (1, 4, 7, 10):
            self.assertTrue(y.is_kendra(h))
        for h in (2, 3, 5, 6, 8, 9, 11, 12):
            self.assertFalse(y.is_kendra(h))


class TestMahapurusha(unittest.TestCase):
    def test_all_five_at_exaltation_in_kendra(self):
        for planet, name in y.MAHAPURUSHA_NAMES.items():
            exalt_sign = dg.EXALTATION[planet][0]
            f = y.mahapurusha_yoga(planet, exalt_sign, 1)   # 1st = kendra
            self.assertIsNotNone(f, planet)
            self.assertEqual(f["yoga"], name)
            self.assertEqual(f["dignity"], "exalted")

    def test_own_sign_in_kendra(self):
        # Mars owns Aries(0) and Scorpio(7); place in Scorpio, 10th house.
        f = y.mahapurusha_yoga("mars", 7, 10)
        self.assertIsNotNone(f)
        self.assertEqual(f["dignity"], "own_sign")
        self.assertEqual(f["yoga"], "Ruchaka")

    def test_own_but_not_kendra_is_none(self):
        self.assertIsNone(y.mahapurusha_yoga("mars", 0, 3))   # 3rd = not kendra

    def test_kendra_but_not_dignified_is_none(self):
        # Mars in Gemini (neither own nor exalted), 1st house.
        self.assertIsNone(y.mahapurusha_yoga("mars", 2, 1))

    def test_luminaries_and_nodes_rejected(self):
        for bad in ("sun", "moon", "rahu", "ketu", "pluto"):
            with self.assertRaises(ValueError):
                y.mahapurusha_yoga(bad, 0, 1)


class TestTwoBodyYogas(unittest.TestCase):
    def test_gaja_kesari_kendra_only(self):
        for h_sign_offset, present in [(0, True), (3, True), (6, True), (9, True),
                                       (1, False), (2, False), (4, False)]:
            res = y.gaja_kesari(0, h_sign_offset)
            self.assertEqual(res["present"], present, h_sign_offset)

    def test_budha_aditya_same_sign(self):
        self.assertTrue(y.budha_aditya(4, 4)["present"])
        self.assertFalse(y.budha_aditya(4, 5)["present"])

    def test_chandra_mangala_same_sign(self):
        self.assertTrue(y.chandra_mangala(2, 2)["present"])
        self.assertFalse(y.chandra_mangala(2, 3)["present"])


class TestMoonAssociations(unittest.TestCase):
    def test_sunapha_second_from_moon(self):
        res = y.moon_associations(0, {"venus": 1})   # Taurus = 2nd from Aries Moon
        self.assertTrue(res["sunapha"]["present"])
        self.assertEqual(res["sunapha"]["planets"], ["venus"])
        self.assertFalse(res["anapha"]["present"])

    def test_anapha_twelfth_from_moon(self):
        res = y.moon_associations(0, {"saturn": 11})   # Pisces = 12th
        self.assertTrue(res["anapha"]["present"])
        self.assertFalse(res["sunapha"]["present"])

    def test_durudhara_both(self):
        res = y.moon_associations(0, {"venus": 1, "saturn": 11})
        self.assertTrue(res["durudhara"]["present"])

    def test_sun_never_counts(self):
        # Sun in 2nd from Moon must NOT create Sunapha (luminary excluded).
        res = y.moon_associations(0, {"sun": 1})
        self.assertFalse(res["sunapha"]["present"])

    def test_kemadruma_when_isolated(self):
        res = y.moon_associations(0, {"mars": 4})   # only Mars, in 5th
        self.assertTrue(res["kemadruma"]["present"])

    def test_no_kemadruma_when_conjunct_moon(self):
        res = y.moon_associations(0, {"mars": 0})   # Mars with the Moon
        self.assertFalse(res["kemadruma"]["present"])
        self.assertEqual(res["kemadruma"]["conjunct_moon"], ["mars"])

    def test_nodes_off_by_default_on_when_asked(self):
        off = y.moon_associations(0, {"rahu": 1})
        self.assertFalse(off["sunapha"]["present"])
        on = y.moon_associations(0, {"rahu": 1}, include_nodes=True)
        self.assertTrue(on["sunapha"]["present"])


class TestAdhiYoga(unittest.TestCase):
    def test_strict_all_three_houses(self):
        # Jupiter 6th, Venus 7th, Mercury 8th from Moon(Aries 0).
        res = y.adhi_yoga(0, {"jupiter": 5, "venus": 6, "mercury": 7})
        self.assertTrue(res["present_strict"])
        self.assertTrue(res["present_lenient"])
        self.assertEqual(res["houses_occupied"], [6, 7, 8])

    def test_lenient_only(self):
        res = y.adhi_yoga(0, {"jupiter": 5})   # only 6th
        self.assertFalse(res["present_strict"])
        self.assertTrue(res["present_lenient"])

    def test_absent(self):
        res = y.adhi_yoga(0, {"jupiter": 0})   # 1st, not in 6/7/8
        self.assertFalse(res["present_lenient"])

    def test_malefics_do_not_count(self):
        res = y.adhi_yoga(0, {"saturn": 5, "mars": 6, "sun": 7})
        self.assertFalse(res["present_lenient"])


class TestParivartana(unittest.TestCase):
    def test_mutual_exchange_detected(self):
        # Sun in Aries (lord Mars), Mars in Leo (lord Sun) -> exchange.
        pairs = y.parivartana_pairs({"sun": 0, "mars": 4})
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["planets"], ["mars", "sun"])

    def test_no_exchange(self):
        self.assertEqual(y.parivartana_pairs({"sun": 0, "mars": 1}), [])

    def test_nodes_ignored(self):
        # Rahu/Ketu have no lordship; never form a parivartana.
        self.assertEqual(y.parivartana_pairs({"rahu": 0, "ketu": 6}), [])

    def test_own_sign_is_not_parivartana(self):
        # A planet in its own sign is not an exchange with itself.
        self.assertEqual(y.parivartana_pairs({"mars": 0}), [])


class TestMangalDosha(unittest.TestCase):
    def test_house_membership_with_and_without_second(self):
        self.assertTrue(y.mangal_dosha_from_house(2, include_second=True))
        self.assertFalse(y.mangal_dosha_from_house(2, include_second=False))
        for h in (1, 4, 7, 8, 12):
            self.assertTrue(y.mangal_dosha_from_house(h, include_second=True))
            self.assertTrue(y.mangal_dosha_from_house(h, include_second=False))
        for h in (3, 5, 6, 9, 10, 11):
            self.assertFalse(y.mangal_dosha_from_house(h, include_second=True))

    def test_per_reference_reported(self):
        # Mars in Cancer(3). Lagna Aries(0) -> 4th (manglik). Moon Capricorn(9) -> 7th (manglik).
        res = y.mangal_dosha(3, {"ascendant": 0, "moon": 9, "venus": 2},
                             include_second=True)
        self.assertTrue(res["per_reference"]["lagna"]["manglik"])
        self.assertEqual(res["per_reference"]["lagna"]["mars_house"], 4)
        self.assertTrue(res["per_reference"]["moon"]["manglik"])
        self.assertIn("venus", res["per_reference"])

    def test_missing_reference_skipped(self):
        res = y.mangal_dosha(3, {"ascendant": 0})
        self.assertEqual(set(res["per_reference"]), {"lagna"})


class TestKaalSarp(unittest.TestCase):
    def test_all_one_side_present(self):
        lons = {"sun": 30, "moon": 60, "mars": 90, "mercury": 45,
                "jupiter": 120, "venus": 100, "saturn": 150}
        res = y.kaal_sarp(0, 180, lons)
        self.assertTrue(res["present"])
        self.assertEqual(res["side"], "rahu_to_ketu")

    def test_straddle_absent(self):
        lons = {"sun": 30, "moon": 60, "mars": 90, "mercury": 45,
                "jupiter": 120, "venus": 100, "saturn": 200}   # one past Ketu
        self.assertFalse(y.kaal_sarp(0, 180, lons)["present"])

    def test_other_side(self):
        lons = {b: v for b, v in zip(y.CLASSICAL_GRAHAS,
                                     (200, 220, 240, 260, 280, 300, 350))}
        res = y.kaal_sarp(0, 180, lons)
        self.assertTrue(res["present"])
        self.assertEqual(res["side"], "ketu_to_rahu")

    def test_missing_planet_not_determinable(self):
        res = y.kaal_sarp(0, 180, {"sun": 30})
        self.assertFalse(res["determinable"])
        self.assertIsNone(res["present"])

    def test_boundary_conjunction_flagged(self):
        lons = {"sun": 0, "moon": 60, "mars": 90, "mercury": 45,
                "jupiter": 120, "venus": 100, "saturn": 150}   # Sun on Rahu
        res = y.kaal_sarp(0, 180, lons)
        self.assertTrue(res["boundary_conjunction"])


class TestConventions(unittest.TestCase):
    def test_identity(self):
        c = y.conventions()
        self.assertEqual(c["system"], "parashari_yoga_dosha_detection")

    def test_flags_and_deferrals_present(self):
        c = y.conventions()
        self.assertTrue(any("Mangal" in s for s in c["convention_flagged"]))
        self.assertTrue(any("Kaal-Sarp" in s for s in c["convention_flagged"]))
        names = {d["name"] for d in c["deferred"]}
        self.assertIn("Raja yogas", names)
        self.assertIn("Sade Sati", names)
        self.assertIn("stage-1 independent cross-check", c["verification"])

    def test_no_interpretation_claim(self):
        self.assertIn("NO interpretation", y.conventions()["scope"])


class TestImportAsserts(unittest.TestCase):
    def test_mahapurusha_is_five_non_luminaries(self):
        self.assertEqual(set(y.MAHAPURUSHA_NAMES),
                         {"mars", "mercury", "jupiter", "venus", "saturn"})

    def test_mangal_sets_differ_by_second(self):
        self.assertEqual(
            set(y.MANGAL_HOUSES_WITH_SECOND) - set(y.MANGAL_HOUSES_WITHOUT_SECOND),
            {2})


if __name__ == "__main__":
    unittest.main()
