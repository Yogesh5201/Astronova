"""Unit tests for BirthData validation in the data contract (offline)."""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.contract import BirthData
from astrova_ephemeris.errors import BirthDataError


def _valid(**over):
    kw = dict(year=1990, month=1, day=1, hour=12, minute=0, second=0,
              latitude=28.6139, longitude=77.2090, iana_timezone="Asia/Kolkata")
    kw.update(over)
    return BirthData(**kw)


class TestBirthData(unittest.TestCase):
    def test_valid_construction(self):
        b = _valid(place_label="New Delhi")
        self.assertEqual(b.iana_timezone, "Asia/Kolkata")
        self.assertEqual(b.time_accuracy, "exact")
        self.assertEqual(b.fold, 0)

    def test_to_dict_is_plain(self):
        d = _valid().to_dict()
        self.assertEqual(d["latitude"], 28.6139)
        self.assertIn("iana_timezone", d)

    def test_latitude_bounds(self):
        _valid(latitude=90.0)
        _valid(latitude=-90.0)
        with self.assertRaises(BirthDataError):
            _valid(latitude=90.0001)
        with self.assertRaises(BirthDataError):
            _valid(latitude=-91.0)

    def test_longitude_bounds(self):
        _valid(longitude=180.0)
        _valid(longitude=-180.0)
        with self.assertRaises(BirthDataError):
            _valid(longitude=180.5)
        with self.assertRaises(BirthDataError):
            _valid(longitude=-181.0)

    def test_time_accuracy_vocabulary(self):
        for good in ("exact", "approximate", "unknown"):
            _valid(time_accuracy=good)
        with self.assertRaises(BirthDataError):
            _valid(time_accuracy="rectified")


if __name__ == "__main__":
    unittest.main()
