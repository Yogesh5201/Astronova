"""
Unit tests for local civil time -> UTC conversion (offline).

Exercises the boundary cases the spec calls out: half-hour offsets, DST-active
vs standard-time, the spring-forward gap (non-existent local times), the
fall-back overlap (ambiguous local times), the date line, and historical dates.

Requires the IANA tz database (system zoneinfo on Linux/macOS; the `tzdata`
package on Windows).
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.timezone import local_to_utc
from astrova_ephemeris.errors import TimezoneResolutionError, BirthDataError


class TestHalfHourOffset(unittest.TestCase):
    def test_ist_noon(self):
        r = local_to_utc(1990, 1, 1, 12, 0, 0, iana_timezone="Asia/Kolkata")
        self.assertEqual(r.utc_iso, "1990-01-01T06:30:00+00:00")
        self.assertAlmostEqual(r.utc_offset_hours, 5.5, places=6)
        self.assertFalse(r.is_ambiguous)
        self.assertFalse(r.is_nonexistent)

    def test_ist_early_morning_rolls_to_previous_utc_day(self):
        r = local_to_utc(1985, 10, 20, 6, 30, 0, iana_timezone="Asia/Kolkata")
        self.assertEqual(r.utc_iso, "1985-10-20T01:00:00+00:00")


class TestDstActiveVsStandard(unittest.TestCase):
    def test_new_york_summer_is_edt_minus4(self):
        r = local_to_utc(1985, 7, 4, 9, 15, 0, iana_timezone="America/New_York")
        self.assertEqual(r.utc_iso, "1985-07-04T13:15:00+00:00")
        self.assertAlmostEqual(r.utc_offset_hours, -4.0, places=6)
        self.assertEqual(r.tzname, "EDT")

    def test_new_york_winter_is_est_minus5(self):
        r = local_to_utc(1985, 1, 4, 9, 15, 0, iana_timezone="America/New_York")
        self.assertEqual(r.utc_iso, "1985-01-04T14:15:00+00:00")
        self.assertAlmostEqual(r.utc_offset_hours, -5.0, places=6)
        self.assertEqual(r.tzname, "EST")


class TestDateLine(unittest.TestCase):
    def test_auckland_nzdt_plus13(self):
        r = local_to_utc(1999, 12, 31, 23, 30, 0, iana_timezone="Pacific/Auckland")
        self.assertEqual(r.utc_iso, "1999-12-31T10:30:00+00:00")
        self.assertAlmostEqual(r.utc_offset_hours, 13.0, places=6)


class TestSpringForwardGap(unittest.TestCase):
    def test_nonexistent_local_time_is_flagged(self):
        # US DST 2021 began 2021-03-14 02:00 -> 03:00; 02:30 never existed.
        r = local_to_utc(2021, 3, 14, 2, 30, 0, iana_timezone="America/New_York")
        self.assertTrue(r.is_nonexistent)
        self.assertFalse(r.is_ambiguous)


class TestFallBackOverlap(unittest.TestCase):
    def test_ambiguous_local_time_is_flagged(self):
        # US DST 2021 ended 2021-11-07 02:00 -> 01:00; 01:30 occurred twice.
        r = local_to_utc(2021, 11, 7, 1, 30, 0, iana_timezone="America/New_York")
        self.assertTrue(r.is_ambiguous)
        self.assertFalse(r.is_nonexistent)

    def test_fold_selects_different_instants(self):
        first = local_to_utc(2021, 11, 7, 1, 30, 0, iana_timezone="America/New_York", fold=0)
        second = local_to_utc(2021, 11, 7, 1, 30, 0, iana_timezone="America/New_York", fold=1)
        self.assertNotEqual(first.utc_iso, second.utc_iso)


class TestErrors(unittest.TestCase):
    def test_unknown_timezone_raises(self):
        with self.assertRaises(TimezoneResolutionError):
            local_to_utc(1990, 1, 1, 12, 0, 0, iana_timezone="Mars/Olympus_Mons")

    def test_invalid_fold_raises(self):
        with self.assertRaises(BirthDataError):
            local_to_utc(1990, 1, 1, 12, 0, 0, iana_timezone="Asia/Kolkata", fold=2)

    def test_invalid_calendar_date_raises(self):
        with self.assertRaises(BirthDataError):
            local_to_utc(2001, 2, 29, 12, 0, 0, iana_timezone="Asia/Kolkata")


if __name__ == "__main__":
    unittest.main()
