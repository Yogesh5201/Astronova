"""
Pure, offline tests for the Shadbala (six-fold strength) engine.

No Swiss Ephemeris. Run with:  python -m unittest tests.test_shadbala
Every asserted value is either an UNDISPUTED classical constant or hand-derived
from the documented formula; nothing here self-certifies a disputed weight.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import shadbala as sb  # noqa: E402
from astrova_ephemeris import vedic_math as vm  # noqa: E402
from astrova_ephemeris import dignities as dg  # noqa: E402


class TestNaisargikaBala(unittest.TestCase):
    def test_sun_is_exactly_sixty(self):
        self.assertEqual(sb.naisargika_bala("sun"), 60.0)

    def test_saturn_is_sixty_over_seven(self):
        self.assertAlmostEqual(sb.naisargika_bala("saturn"), 60.0 / 7.0, places=2)

    def test_full_ordering(self):
        order = ["sun", "moon", "venus", "jupiter", "mercury", "mars", "saturn"]
        vals = [sb.naisargika_bala(p) for p in order]
        self.assertEqual(vals, sorted(vals, reverse=True))

    def test_scheme_is_sixty_times_rank_over_seven(self):
        # rank 7..1 for sun..saturn
        self.assertAlmostEqual(sb.naisargika_bala("moon"), 60.0 * 6 / 7, places=2)
        self.assertAlmostEqual(sb.naisargika_bala("mars"), 60.0 * 2 / 7, places=2)

    def test_case_insensitive(self):
        self.assertEqual(sb.naisargika_bala("SUN"), 60.0)


class TestUcchaBala(unittest.TestCase):
    def test_sixty_at_deep_exaltation_all_planets(self):
        for p, (sign, deg) in dg.EXALTATION.items():
            lon = sign * 30.0 + deg
            self.assertAlmostEqual(sb.uccha_bala(p, lon), 60.0, places=2,
                                   msg=f"{p} should be 60 at deep exaltation")

    def test_zero_at_deep_debilitation_all_planets(self):
        for p, (sign, deg) in dg.EXALTATION.items():
            debil_lon = ((sign + 6) % 12) * 30.0 + deg
            self.assertAlmostEqual(sb.uccha_bala(p, debil_lon), 0.0, places=2,
                                   msg=f"{p} should be 0 at deep debilitation")

    def test_thirty_at_ninety_degrees_from_debilitation(self):
        # Sun: debilitation at Libra 10 = 190°. 90° away → 30 virupas.
        self.assertAlmostEqual(sb.uccha_bala("sun", 100.0), 30.0, places=2)
        self.assertAlmostEqual(sb.uccha_bala("sun", 280.0), 30.0, places=2)

    def test_normalizes_longitude(self):
        self.assertAlmostEqual(sb.uccha_bala("sun", 10.0),
                               sb.uccha_bala("sun", 370.0), places=6)

    def test_in_range_zero_to_sixty(self):
        for lon in range(0, 360, 7):
            v = sb.uccha_bala("mars", float(lon))
            self.assertTrue(0.0 <= v <= 60.0)


class TestKendradiBala(unittest.TestCase):
    def test_kendra_houses_sixty(self):
        for h in (1, 4, 7, 10):
            self.assertEqual(sb.kendradi_bala(h), 60.0)

    def test_panaphara_houses_thirty(self):
        for h in (2, 5, 8, 11):
            self.assertEqual(sb.kendradi_bala(h), 30.0)

    def test_apoklima_houses_fifteen(self):
        for h in (3, 6, 9, 12):
            self.assertEqual(sb.kendradi_bala(h), 15.0)

    def test_out_of_range_raises(self):
        with self.assertRaises(ValueError):
            sb.kendradi_bala(0)
        with self.assertRaises(ValueError):
            sb.kendradi_bala(13)


class TestOjhayugmaBala(unittest.TestCase):
    def test_sun_favors_odd_signs(self):
        # Aries (idx0, 1-based odd) favorable for sun.
        self.assertEqual(sb.ojhayugma_bala("sun", 5.0), 15.0)
        # Taurus (idx1, even) unfavorable.
        self.assertEqual(sb.ojhayugma_bala("sun", 35.0), 0.0)

    def test_moon_and_venus_favor_even_signs(self):
        self.assertEqual(sb.ojhayugma_bala("moon", 35.0), 15.0)   # Taurus even
        self.assertEqual(sb.ojhayugma_bala("moon", 5.0), 0.0)     # Aries odd
        self.assertEqual(sb.ojhayugma_bala("venus", 35.0), 15.0)

    def test_by_sign_variant_matches(self):
        self.assertEqual(sb.ojhayugma_bala_by_sign("sun", 0), 15.0)
        self.assertEqual(sb.ojhayugma_bala_by_sign("moon", 1), 15.0)


class TestDrekkanaBala(unittest.TestCase):
    def test_male_planets_first_decanate(self):
        for p in ("sun", "mars", "jupiter"):
            self.assertEqual(sb.drekkana_bala(p, 5.0), 15.0)     # 1st decanate
            self.assertEqual(sb.drekkana_bala(p, 15.0), 0.0)     # 2nd decanate

    def test_female_planets_third_decanate(self):
        for p in ("moon", "venus"):
            self.assertEqual(sb.drekkana_bala(p, 25.0), 15.0)    # 3rd decanate
            self.assertEqual(sb.drekkana_bala(p, 5.0), 0.0)

    def test_neutral_planets_second_decanate(self):
        for p in ("mercury", "saturn"):
            self.assertEqual(sb.drekkana_bala(p, 15.0), 15.0)    # 2nd decanate
            self.assertEqual(sb.drekkana_bala(p, 5.0), 0.0)


class TestDigBala(unittest.TestCase):
    ASC = 100.0

    def test_strong_cusp_gives_sixty(self):
        # Jupiter/Mercury strong at 1st (asc). Sun/Mars 10th. Saturn 7th. Moon/Venus 4th.
        self.assertAlmostEqual(
            sb.dig_bala_from_longitudes("jupiter", self.ASC, self.ASC), 60.0, places=2)
        tenth = vm.normalize_longitude(self.ASC + 9 * 30)
        self.assertAlmostEqual(
            sb.dig_bala_from_longitudes("sun", tenth, self.ASC), 60.0, places=2)
        seventh = vm.normalize_longitude(self.ASC + 6 * 30)
        self.assertAlmostEqual(
            sb.dig_bala_from_longitudes("saturn", seventh, self.ASC), 60.0, places=2)
        fourth = vm.normalize_longitude(self.ASC + 3 * 30)
        self.assertAlmostEqual(
            sb.dig_bala_from_longitudes("moon", fourth, self.ASC), 60.0, places=2)

    def test_weak_cusp_gives_zero(self):
        # Jupiter weak point is opposite the ascendant.
        weak = vm.normalize_longitude(self.ASC + 180.0)
        self.assertAlmostEqual(
            sb.dig_bala_from_longitudes("jupiter", weak, self.ASC), 0.0, places=2)

    def test_ninety_degrees_gives_thirty(self):
        ninety = vm.normalize_longitude(self.ASC + 90.0)
        self.assertAlmostEqual(
            sb.dig_bala_from_longitudes("jupiter", ninety, self.ASC), 30.0, places=2)

    def test_raw_dig_bala_folds_arc(self):
        self.assertAlmostEqual(sb.dig_bala("sun", 180.0), 60.0, places=2)
        self.assertAlmostEqual(sb.dig_bala("sun", 270.0), 30.0, places=2)
        self.assertAlmostEqual(sb.dig_bala("sun", 0.0), 0.0, places=2)


class TestPakshaBala(unittest.TestCase):
    def test_benefic_strong_at_full_moon(self):
        # Full moon = 180° elongation.
        self.assertAlmostEqual(sb.paksha_bala("jupiter", 0.0, 180.0), 60.0, places=2)
        self.assertAlmostEqual(sb.paksha_bala("venus", 0.0, 180.0), 60.0, places=2)

    def test_benefic_weak_at_new_moon(self):
        self.assertAlmostEqual(sb.paksha_bala("jupiter", 0.0, 0.0), 0.0, places=2)

    def test_malefic_is_mirror_of_benefic(self):
        for elong in (0.0, 45.0, 90.0, 180.0):
            b = sb.paksha_bala("jupiter", 0.0, elong)
            m = sb.paksha_bala("saturn", 0.0, elong)
            self.assertAlmostEqual(b + m, 60.0, places=2)

    def test_symmetric_in_elongation(self):
        # 270° elongation folds to 90°.
        self.assertAlmostEqual(sb.paksha_bala("jupiter", 0.0, 90.0),
                               sb.paksha_bala("jupiter", 0.0, 270.0), places=2)


class TestNathonnathaBala(unittest.TestCase):
    def test_mercury_always_full(self):
        for h in (0.0, 6.0, 12.0, 18.0):
            self.assertEqual(sb.nathonnatha_bala("mercury", h), 60.0)

    def test_diurnal_strong_at_noon(self):
        for p in ("sun", "jupiter", "venus"):
            self.assertAlmostEqual(sb.nathonnatha_bala(p, 12.0), 60.0, places=2)
            self.assertAlmostEqual(sb.nathonnatha_bala(p, 0.0), 0.0, places=2)

    def test_nocturnal_strong_at_midnight(self):
        for p in ("moon", "mars", "saturn"):
            self.assertAlmostEqual(sb.nathonnatha_bala(p, 0.0), 60.0, places=2)
            self.assertAlmostEqual(sb.nathonnatha_bala(p, 12.0), 0.0, places=2)

    def test_diurnal_and_nocturnal_sum_to_sixty(self):
        for h in (0.0, 3.0, 6.0, 9.0, 12.0):
            self.assertAlmostEqual(
                sb.nathonnatha_bala("sun", h) + sb.nathonnatha_bala("moon", h),
                60.0, places=2)


class TestTribhagaBala(unittest.TestCase):
    def test_jupiter_always_sixty(self):
        self.assertEqual(sb.tribhaga_bala("jupiter", True, 0), 60.0)
        self.assertEqual(sb.tribhaga_bala("jupiter", False, 2), 60.0)

    def test_day_portion_lords(self):
        # day parts → mercury, sun, saturn
        self.assertEqual(sb.tribhaga_bala("mercury", True, 0), 60.0)
        self.assertEqual(sb.tribhaga_bala("sun", True, 1), 60.0)
        self.assertEqual(sb.tribhaga_bala("saturn", True, 2), 60.0)
        self.assertEqual(sb.tribhaga_bala("moon", True, 0), 0.0)

    def test_night_portion_lords(self):
        # night parts → moon, venus, mars
        self.assertEqual(sb.tribhaga_bala("moon", False, 0), 60.0)
        self.assertEqual(sb.tribhaga_bala("venus", False, 1), 60.0)
        self.assertEqual(sb.tribhaga_bala("mars", False, 2), 60.0)

    def test_bad_portion_raises(self):
        with self.assertRaises(ValueError):
            sb.tribhaga_bala("sun", True, 3)


class TestCalendarLords(unittest.TestCase):
    def test_weekday_lords(self):
        # Python weekday(): Mon=0..Sun=6
        self.assertEqual(sb.weekday_of(6), "sun")     # Sunday
        self.assertEqual(sb.weekday_of(0), "moon")    # Monday
        self.assertEqual(sb.weekday_of(1), "mars")    # Tuesday
        self.assertEqual(sb.weekday_of(5), "saturn")  # Saturday

    def test_first_hora_of_day_is_weekday_lord(self):
        # Sunday's first hora is ruled by the Sun.
        self.assertEqual(sb.hora_lord(6, 0.0), "sun")
        # Monday's first hora is ruled by the Moon.
        self.assertEqual(sb.hora_lord(0, 0.0), "moon")

    def test_hora_sequence_progresses(self):
        # Sunday: 1st hora Sun, 2nd Venus (Chaldean order).
        self.assertEqual(sb.hora_lord(6, 1.0), "venus")


class TestCheshtaBala(unittest.TestCase):
    def test_sun_and_moon_return_none(self):
        self.assertIsNone(sb.cheshta_bala("sun", 1.0))
        self.assertIsNone(sb.cheshta_bala("moon", 13.0))

    def test_retrograde_is_maximal(self):
        self.assertEqual(sb.cheshta_bala("mars", -0.3), 60.0)
        self.assertEqual(sb.cheshta_bala("saturn", -0.05), 60.0)

    def test_direct_placeholder_when_no_mean_speed(self):
        self.assertEqual(sb.cheshta_bala("mars", 0.5), 30.0)

    def test_direct_scaled_by_mean_speed(self):
        # Stationary (speed→0) is strongest when a mean speed is given.
        self.assertAlmostEqual(sb.cheshta_bala("mars", 0.0, mean_speed=0.52),
                               60.0, places=2)
        # Moving at mean speed → 0.
        self.assertAlmostEqual(sb.cheshta_bala("mars", 0.52, mean_speed=0.52),
                               0.0, places=2)


class TestSaptavargajaBala(unittest.TestCase):
    def test_structure_and_total(self):
        res = sb.saptavargaja_bala("sun", 4 * 30 + 15)   # Sun in Leo 15°
        self.assertIn("total", res)
        self.assertIn("per_varga", res)
        self.assertEqual(set(res["per_varga"]), set(sb.SAPTAVARGA_KEYS))
        derived = round(sum(v["virupas"] for v in res["per_varga"].values()), 2)
        self.assertEqual(res["total"], derived)

    def test_d1_dignity_matches_sign(self):
        # Leo is the Sun's MOOLATRIKONA sign — sign-based varga dignity yields
        # moolatrikona (45), which outranks own by precedence.
        res = sb.saptavargaja_bala("sun", 4 * 30 + 15)
        self.assertEqual(res["per_varga"]["D1"]["dignity"], "moolatrikona")
        self.assertEqual(res["per_varga"]["D1"]["virupas"], 45.0)

    def test_own_sign_non_moolatrikona(self):
        # Mars owns Aries (its MT) AND Scorpio (own, not MT). Scorpio → own_sign.
        self.assertEqual(sb._varga_sign_dignity("mars", 7), "own_sign")
        self.assertEqual(sb._varga_sign_dignity("mars", 0), "moolatrikona")

    def test_exaltation_sign_scored(self):
        # Sun in Aries (exaltation) D1.
        res = sb.saptavargaja_bala("sun", 5.0)
        self.assertEqual(res["per_varga"]["D1"]["dignity"], "exalted")

    def test_varga_sign_dignity_debilitation(self):
        # Sun debilitated in Libra (idx 6).
        self.assertEqual(sb._varga_sign_dignity("sun", 6), "debilitated")


class TestCombine(unittest.TestCase):
    def test_sums_present_sources(self):
        res = sb.combine_shadbala(
            {"sthana": 100.0, "dig": 40.0, "kala": 120.0,
             "cheshta": 60.0, "naisargika": 60.0, "drik": 20.0})
        self.assertEqual(res["total_virupas"], 400.0)
        self.assertAlmostEqual(res["total_rupas"], 400.0 / 60.0, places=3)
        self.assertTrue(res["complete"])
        self.assertEqual(res["sources_omitted"], [])

    def test_omitted_sources_reported_not_zeroed(self):
        res = sb.combine_shadbala(
            {"sthana": 100.0, "dig": 40.0, "kala": 120.0,
             "cheshta": 60.0, "naisargika": 60.0, "drik": None})
        self.assertEqual(res["total_virupas"], 380.0)
        self.assertFalse(res["complete"])
        self.assertIn("drik", res["sources_omitted"])


class TestNodeRejection(unittest.TestCase):
    def test_nodes_rejected_everywhere(self):
        for node in ("rahu", "ketu"):
            with self.assertRaises(ValueError):
                sb.naisargika_bala(node)
            with self.assertRaises(ValueError):
                sb.uccha_bala(node, 10.0)
            with self.assertRaises(ValueError):
                sb.saptavargaja_bala(node, 10.0)
            with self.assertRaises(ValueError):
                sb.cheshta_bala(node, -0.1)

    def test_unknown_graha_raises(self):
        with self.assertRaises(ValueError):
            sb.naisargika_bala("pluto")


class TestConventions(unittest.TestCase):
    def test_identity_and_unit(self):
        c = sb.conventions()
        self.assertEqual(c["system"], "parashari_shadbala")
        self.assertIn("virupa", c["unit"])

    def test_flags_disputed_and_out_of_scope(self):
        c = sb.conventions()
        self.assertTrue(any("saptavargaja" in s for s in c["convention_flagged"]))
        self.assertTrue(any("ayana" in s for s in c["out_of_scope_refused"]))
        self.assertTrue(any("drik" in s for s in c["out_of_scope_refused"]))
        self.assertIn("stage-1 independent cross-check", c["verification"])

    def test_nodes_out_of_scope_documented(self):
        self.assertIn("Rahu/Ketu", sb.conventions()["scope"])


class TestSthanaAndKalaAggregates(unittest.TestCase):
    def test_sthana_sums_its_components(self):
        res = sb.sthana_bala("mars", 5.0, house=1)   # Mars in Aries, 1st house
        comp = res["components"]
        self.assertAlmostEqual(res["total"], round(sum(comp.values()), 2), places=2)
        self.assertEqual(comp["kendradi"], 60.0)      # 1st house = kendra
        self.assertEqual(set(comp), {"uccha", "saptavargaja", "ojhayugma_rashi",
                                     "ojhayugma_navamsa", "kendradi", "drekkana"})

    def test_sthana_carries_saptavargaja_detail(self):
        res = sb.sthana_bala("sun", 4 * 30 + 15, house=4)
        self.assertEqual(set(res["saptavargaja_detail"]), set(sb.SAPTAVARGA_KEYS))

    def test_kala_sums_and_awards_lord_bonuses(self):
        res = sb.kala_bala(
            "sun", sun_longitude=0.0, moon_longitude=180.0,
            hours_from_midnight=12.0, is_daytime=True, portion=1,
            weekday_lord_graha="sun", hora_lord_graha="moon")
        comp = res["components"]
        self.assertEqual(comp["vara"], 45.0)          # sun IS the weekday lord
        self.assertEqual(comp["hora"], 0.0)           # sun is NOT the hora lord
        self.assertEqual(comp["nathonnatha"], 60.0)   # diurnal sun at noon
        self.assertAlmostEqual(res["total"], round(sum(comp.values()), 2), places=2)

    def test_kala_hora_lord_bonus(self):
        res = sb.kala_bala(
            "moon", sun_longitude=0.0, moon_longitude=90.0,
            hours_from_midnight=0.0, is_daytime=False, portion=0,
            weekday_lord_graha="sun", hora_lord_graha="moon")
        self.assertEqual(res["components"]["hora"], 60.0)


if __name__ == "__main__":
    unittest.main()
