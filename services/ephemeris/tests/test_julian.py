"""Unit tests for the pure Julian Day cross-check math (offline)."""
from __future__ import annotations

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.julian import julian_day_ut, decimal_hours
from astrova_ephemeris.errors import BirthDataError

UTC = timezone.utc


class TestDecimalHours(unittest.TestCase):
    def test_midday(self):
        self.assertAlmostEqual(decimal_hours(datetime(2000, 1, 1, 12, 0, 0)), 12.0, places=9)

    def test_half_hour(self):
        self.assertAlmostEqual(decimal_hours(datetime(2000, 1, 1, 6, 30, 0)), 6.5, places=9)

    def test_seconds_and_micros(self):
        self.assertAlmostEqual(
            decimal_hours(datetime(2000, 1, 1, 0, 0, 36)), 0.01, places=9)


class TestJulianDay(unittest.TestCase):
    def test_j2000_reference_epoch(self):
        # The defining epoch: 2000-01-01 12:00 UTC == JD 2451545.0
        jd = julian_day_ut(datetime(2000, 1, 1, 12, 0, 0, tzinfo=UTC))
        self.assertAlmostEqual(jd, 2451545.0, places=9)

    def test_unix_epoch(self):
        # 1970-01-01 00:00 UTC == JD 2440587.5 (standard constant)
        jd = julian_day_ut(datetime(1970, 1, 1, 0, 0, 0, tzinfo=UTC))
        self.assertAlmostEqual(jd, 2440587.5, places=6)

    def test_half_day_offset(self):
        # midnight is exactly 0.5 day before the defining noon epoch
        jd = julian_day_ut(datetime(2000, 1, 1, 0, 0, 0, tzinfo=UTC))
        self.assertAlmostEqual(jd, 2451544.5, places=9)

    def test_timezone_is_converted_to_utc(self):
        # Same instant expressed at +05:30 must yield the same JD.
        ist = timezone(timedelta(hours=5, minutes=30))
        jd_utc = julian_day_ut(datetime(2000, 1, 1, 12, 0, 0, tzinfo=UTC))
        jd_ist = julian_day_ut(datetime(2000, 1, 1, 17, 30, 0, tzinfo=ist))
        self.assertAlmostEqual(jd_utc, jd_ist, places=9)

    def test_naive_datetime_rejected(self):
        with self.assertRaises(BirthDataError):
            julian_day_ut(datetime(2000, 1, 1, 12, 0, 0))

    def test_monotonic_increasing(self):
        base = datetime(1985, 6, 1, 0, 0, 0, tzinfo=UTC)
        prev = None
        for days in range(0, 400, 7):
            jd = julian_day_ut(base + timedelta(days=days))
            if prev is not None:
                self.assertGreater(jd, prev)
            prev = jd


if __name__ == "__main__":
    unittest.main()
