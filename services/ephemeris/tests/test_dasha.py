"""
Unit, invariant and property tests for the Vimshottari dasha engine (offline).

The dasha engine is pure arithmetic over (Moon longitude, birth instant), so —
like vedic_math — it can be exhaustively tested with NO Swiss Ephemeris:

  * exact known placements (Moon at a nakshatra start / midpoint),
  * structural invariants (durations sum to 120y; sub-periods tile their parent;
    periods are contiguous with no gaps or overlaps; lord order is correct),
  * a property sweep asserting those invariants hold for Moon longitudes all
    around the circle,
  * the configurable year-length behaves as documented.

One test ties the engine to the VERIFIED reference chart (New Delhi 1990-01-01
12:00 IST, Moon 306.465258°): a discrete, exactly-checkable fact (starting
Mahadasha lord = Mars) — no fabricated numbers.
"""
from __future__ import annotations

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import dasha
from astrova_ephemeris import vedic_math as vm
from astrova_ephemeris.errors import BirthDataError

# datetime contiguity tolerance. Boundaries are built via timedelta arithmetic
# that rounds to the microsecond, so ~µs drift is expected; a real duration bug
# would be off by days to years. 1 ms is safely below that and above the noise.
CONTIG_TOL = timedelta(milliseconds=1)

BIRTH = datetime(1990, 1, 1, 6, 30, 0, tzinfo=timezone.utc)  # ref chart UTC


def _dt(iso: str) -> datetime:
    return datetime.fromisoformat(iso)


class TestConstants(unittest.TestCase):
    def test_periods_sum_to_120(self):
        self.assertAlmostEqual(sum(dasha.VIMSHOTTARI_YEARS.values()), 120.0, places=9)

    def test_order_has_nine_unique_lords(self):
        self.assertEqual(len(dasha.VIMSHOTTARI_ORDER), 9)
        self.assertEqual(len(set(dasha.VIMSHOTTARI_ORDER)), 9)

    def test_order_matches_nakshatra_lord_cycle(self):
        # This is the single source-of-truth link: the 27 nakshatra lords are
        # exactly the 9 Vimshottari lords repeated three times.
        self.assertEqual(
            tuple(n[2] for n in vm.NAKSHATRAS),
            dasha.VIMSHOTTARI_ORDER * 3,
        )

    def test_conventions_are_reported(self):
        c = dasha.conventions()
        self.assertEqual(c["system"], "vimshottari")
        self.assertEqual(c["total_years"], 120.0)
        self.assertEqual(tuple(c["order"]), dasha.VIMSHOTTARI_ORDER)
        self.assertEqual(c["year_days"], dasha.DASHA_YEAR_DAYS)


class TestStartingDasha(unittest.TestCase):
    def test_moon_at_zero_is_ketu_full_balance(self):
        lord, elapsed, balance = dasha.starting_dasha(0.0)
        self.assertEqual(lord, "ketu")
        self.assertAlmostEqual(elapsed, 0.0, places=9)
        self.assertAlmostEqual(balance, 7.0, places=9)

    def test_moon_at_nakshatra_midpoint_is_half_elapsed(self):
        # Middle of Ashwini (Ketu): exactly half the 7-year Mahadasha elapsed.
        lon = vm.NAKSHATRA_ARC * 0.5
        lord, elapsed, balance = dasha.starting_dasha(lon)
        self.assertEqual(lord, "ketu")
        self.assertAlmostEqual(elapsed, 3.5, places=6)
        self.assertAlmostEqual(balance, 3.5, places=6)

    def test_moon_in_bharani_is_venus(self):
        # 14.0° is inside Bharani (2nd nakshatra, lord Venus).
        lord, elapsed, balance = dasha.starting_dasha(14.0)
        self.assertEqual(lord, "venus")
        # fraction = (14 - 13.3333..)/13.3333.. = 0.05 -> elapsed 1.0 of 20y
        self.assertAlmostEqual(elapsed, 1.0, places=4)
        self.assertAlmostEqual(balance, 19.0, places=4)

    def test_elapsed_plus_balance_equals_full_period(self):
        for lon in (0.0, 33.0, 123.456, 200.0, 299.9, 359.99):
            lord, elapsed, balance = dasha.starting_dasha(lon)
            self.assertAlmostEqual(
                elapsed + balance, dasha.VIMSHOTTARI_YEARS[lord], places=6,
                msg=f"elapsed+balance != full at {lon}",
            )

    def test_lord_matches_moon_nakshatra_lord(self):
        for lon in (0.0, 20.0, 55.5, 111.1, 250.25, 359.5):
            lord, _, _ = dasha.starting_dasha(lon)
            self.assertEqual(lord, vm.nakshatra(lon)["lord"], f"lord mismatch at {lon}")


class TestReferenceChart(unittest.TestCase):
    """Tie to the verified engine output without fabricating numeric values."""

    def test_reference_moon_starts_mars_mahadasha(self):
        # Moon 306.465258° -> Dhanishta pada 4, whose lord is Mars.
        lord, elapsed, balance = dasha.starting_dasha(306.465258)
        self.assertEqual(lord, "mars")
        self.assertTrue(0.0 < balance < 7.0)
        self.assertTrue(0.0 < elapsed < 7.0)

    def test_reference_birth_inside_first_maha(self):
        tree = dasha.build_vimshottari(BIRTH, 306.465258, levels=1)
        first = tree[0]
        self.assertEqual(first.lord, "mars")
        self.assertLessEqual(_dt(first.start_iso), BIRTH)
        self.assertLess(BIRTH, _dt(first.end_iso))


class TestTreeStructure(unittest.TestCase):
    def setUp(self):
        # A generic non-boundary Moon longitude.
        self.tree = dasha.build_vimshottari(BIRTH, 123.456, levels=3)

    def test_nine_mahadashas(self):
        self.assertEqual(len(self.tree), 9)

    def test_maha_durations_sum_to_120(self):
        total = sum(p.duration_years for p in self.tree)
        self.assertAlmostEqual(total, 120.0, places=6)

    def test_maha_lords_follow_order_from_start(self):
        start = self.tree[0].lord
        i = dasha.VIMSHOTTARI_ORDER.index(start)
        expected = [dasha.VIMSHOTTARI_ORDER[(i + k) % 9] for k in range(9)]
        self.assertEqual([p.lord for p in self.tree], expected)

    def test_each_maha_has_nine_antardashas(self):
        for p in self.tree:
            self.assertEqual(len(p.sub_periods), 9, f"{p.lord} maha")

    def test_first_antardasha_lord_equals_maha_lord(self):
        for p in self.tree:
            self.assertEqual(p.sub_periods[0].lord, p.lord, f"{p.lord} maha")

    def test_antardashas_sum_to_maha(self):
        for p in self.tree:
            s = sum(a.duration_years for a in p.sub_periods)
            self.assertAlmostEqual(s, p.duration_years, places=6, msg=f"{p.lord} maha")

    def test_pratyantardashas_sum_to_antar(self):
        for p in self.tree:
            for a in p.sub_periods:
                self.assertEqual(len(a.sub_periods), 9)
                s = sum(x.duration_years for x in a.sub_periods)
                self.assertAlmostEqual(s, a.duration_years, places=6,
                                       msg=f"{p.lord}/{a.lord} antar")

    def test_antardasha_duration_formula(self):
        # antar_years = maha_years * antar_lord_years / 120
        for p in self.tree:
            for a in p.sub_periods:
                expected = p.duration_years * dasha.VIMSHOTTARI_YEARS[a.lord] / 120.0
                self.assertAlmostEqual(a.duration_years, expected, places=9,
                                       msg=f"{p.lord}/{a.lord}")

    def test_levels_parameter_limits_depth(self):
        maha_only = dasha.build_vimshottari(BIRTH, 123.456, levels=1)
        self.assertEqual(maha_only[0].sub_periods, ())
        two = dasha.build_vimshottari(BIRTH, 123.456, levels=2)
        self.assertEqual(len(two[0].sub_periods), 9)
        self.assertEqual(two[0].sub_periods[0].sub_periods, ())


class TestContiguity(unittest.TestCase):
    """No gaps and no overlaps at any level; children tile their parent exactly."""

    def setUp(self):
        self.tree = dasha.build_vimshottari(BIRTH, 200.0, levels=3)

    def _assert_children_tile_parent(self, parent):
        subs = parent.sub_periods
        if not subs:
            return
        # first child starts at parent start; last child ends at parent end
        self.assertLess(abs(_dt(subs[0].start_iso) - _dt(parent.start_iso)), CONTIG_TOL)
        self.assertLess(abs(_dt(subs[-1].end_iso) - _dt(parent.end_iso)), CONTIG_TOL)
        # consecutive children meet exactly (end == next start)
        for a, b in zip(subs, subs[1:]):
            self.assertLess(abs(_dt(a.end_iso) - _dt(b.start_iso)), CONTIG_TOL,
                            msg=f"gap/overlap {a.lord}->{b.lord} under {parent.lord}")
            # ordering: start strictly before end
            self.assertLess(_dt(a.start_iso), _dt(a.end_iso))
        for child in subs:
            self._assert_children_tile_parent(child)

    def test_mahadashas_are_contiguous(self):
        for a, b in zip(self.tree, self.tree[1:]):
            self.assertLess(abs(_dt(a.end_iso) - _dt(b.start_iso)), CONTIG_TOL)

    def test_all_levels_tile_their_parent(self):
        for maha in self.tree:
            self._assert_children_tile_parent(maha)

    def test_total_span_is_120_years(self):
        span = _dt(self.tree[-1].end_iso) - _dt(self.tree[0].start_iso)
        expected = timedelta(days=120.0 * dasha.DASHA_YEAR_DAYS)
        self.assertLess(abs(span - expected), timedelta(seconds=1))


class TestFindActive(unittest.TestCase):
    def setUp(self):
        self.tree = dasha.build_vimshottari(BIRTH, 123.456, levels=3)

    def test_active_at_birth_is_first_maha(self):
        active = dasha.find_active(self.tree, BIRTH)
        self.assertIsNotNone(active.maha)
        self.assertEqual(active.maha.lord, self.tree[0].lord)
        self.assertIsNotNone(active.antar)
        self.assertIsNotNone(active.pratyantar)

    def test_active_chain_is_nested_consistently(self):
        probe = BIRTH + timedelta(days=5000)
        active = dasha.find_active(self.tree, probe)
        self.assertIsNotNone(active.maha)
        # the active antar must be one of the active maha's sub-periods
        self.assertIn(active.antar, active.maha.sub_periods)
        self.assertIn(active.pratyantar, active.antar.sub_periods)
        # probe lies within every level of the chain
        for period in (active.maha, active.antar, active.pratyantar):
            self.assertLessEqual(_dt(period.start_iso), probe)
            self.assertLess(probe, _dt(period.end_iso))

    def test_remaining_days_are_nonnegative_and_ordered(self):
        probe = BIRTH + timedelta(days=3210)
        active = dasha.find_active(self.tree, probe)
        self.assertGreaterEqual(active.remaining_days_pratyantar, 0.0)
        # remaining in the smaller period never exceeds the larger enclosing one
        self.assertLessEqual(active.remaining_days_pratyantar, active.remaining_days_antar + 1e-6)
        self.assertLessEqual(active.remaining_days_antar, active.remaining_days_maha + 1e-6)

    def test_before_and_after_range_returns_none(self):
        before = _dt(self.tree[0].start_iso) - timedelta(days=1)
        after = _dt(self.tree[-1].end_iso) + timedelta(days=1)
        self.assertIsNone(dasha.find_active(self.tree, before).maha)
        self.assertIsNone(dasha.find_active(self.tree, after).maha)

    def test_naive_datetime_treated_as_utc(self):
        naive = BIRTH.replace(tzinfo=None)
        self.assertEqual(
            dasha.find_active(self.tree, naive).maha.lord,
            dasha.find_active(self.tree, BIRTH).maha.lord,
        )


class TestYearLength(unittest.TestCase):
    def test_360_day_year_is_shorter_than_julian(self):
        julian = dasha.build_vimshottari(BIRTH, 0.0, levels=1, year_days=365.25)
        savana = dasha.build_vimshottari(BIRTH, 0.0, levels=1, year_days=360.0)
        span_j = _dt(julian[-1].end_iso) - _dt(julian[0].start_iso)
        span_s = _dt(savana[-1].end_iso) - _dt(savana[0].start_iso)
        self.assertLess(span_s, span_j)
        # exact ratio of the two year-length conventions
        self.assertAlmostEqual(span_s / span_j, 360.0 / 365.25, places=6)

    def test_year_length_is_reported_via_conventions(self):
        self.assertEqual(dasha.conventions()["year_days"], 365.25)


class TestValidation(unittest.TestCase):
    def test_rejects_bad_levels(self):
        for bad in (0, 4, -1):
            with self.assertRaises(BirthDataError):
                dasha.build_vimshottari(BIRTH, 0.0, levels=bad)

    def test_rejects_nonpositive_year_days(self):
        with self.assertRaises(BirthDataError):
            dasha.build_vimshottari(BIRTH, 0.0, year_days=0.0)

    def test_rejects_zero_mahadashas(self):
        with self.assertRaises(BirthDataError):
            dasha.build_vimshottari(BIRTH, 0.0, mahadashas=0)

    def test_can_span_more_than_one_cycle(self):
        tree = dasha.build_vimshottari(BIRTH, 0.0, levels=1, mahadashas=18)
        self.assertEqual(len(tree), 18)
        # lord 10 cycles back to lord 1
        self.assertEqual(tree[0].lord, tree[9].lord)


class TestPropertySweep(unittest.TestCase):
    """Invariants must hold for Moon longitudes all around the circle."""

    def _moons(self):
        step = 2.0
        x = 0.017  # deliberate non-boundary offset
        while x < 360.0:
            yield x
            x += step

    def test_invariants_hold_across_the_circle(self):
        for moon in self._moons():
            tree = dasha.build_vimshottari(BIRTH, moon, levels=2)
            # 9 mahadashas summing to 120 years
            self.assertEqual(len(tree), 9, f"moon={moon}")
            self.assertAlmostEqual(
                sum(p.duration_years for p in tree), 120.0, places=6, msg=f"moon={moon}")
            # birth strictly inside the first mahadasha
            first = tree[0]
            self.assertLessEqual(_dt(first.start_iso), BIRTH, f"moon={moon}")
            self.assertLess(BIRTH, _dt(first.end_iso), f"moon={moon}")
            # starting lord equals the Moon's nakshatra lord
            self.assertEqual(first.lord, vm.nakshatra(moon)["lord"], f"moon={moon}")
            # antardashas tile each mahadasha and stay contiguous
            for p in tree:
                self.assertAlmostEqual(
                    sum(a.duration_years for a in p.sub_periods),
                    p.duration_years, places=6, msg=f"moon={moon} {p.lord}")
                for a, b in zip(p.sub_periods, p.sub_periods[1:]):
                    self.assertLess(
                        abs(_dt(a.end_iso) - _dt(b.start_iso)), CONTIG_TOL,
                        msg=f"moon={moon} gap {a.lord}->{b.lord}")

    def test_every_moon_has_active_period_at_birth(self):
        for moon in self._moons():
            tree = dasha.build_vimshottari(BIRTH, moon, levels=3)
            active = dasha.find_active(tree, BIRTH)
            self.assertIsNotNone(active.maha, f"moon={moon}")
            self.assertIsNotNone(active.pratyantar, f"moon={moon}")


if __name__ == "__main__":
    unittest.main()
