"""PURE tier: request payload → engine BirthData mapping (no web deps).

Verifies that ``build_birth_data`` faithfully constructs the engine's contract
object and that bad input raises the engine's own ``BirthDataError`` (which the
API maps to 422) rather than surfacing later as a 500 — including the calendar
check pydantic ranges cannot express (e.g. Feb 30).
"""

from __future__ import annotations

import unittest

import _support  # noqa: F401 — path bootstrap
from app.engine_bridge import BirthDataError
from app.services.astrology import build_birth_data

_VALID = dict(
    year=1990, month=1, day=1, hour=12, minute=0, second=0,
    latitude=28.6139, longitude=77.2090, iana_timezone="Asia/Kolkata",
)


class BuildBirthDataTests(unittest.TestCase):
    def test_valid_payload_maps_all_fields(self):
        bd = build_birth_data(dict(_VALID, time_accuracy="exact",
                                   place_label="New Delhi, India", fold=0))
        self.assertEqual((bd.year, bd.month, bd.day), (1990, 1, 1))
        self.assertEqual((bd.hour, bd.minute, bd.second), (12, 0, 0))
        self.assertAlmostEqual(bd.latitude, 28.6139)
        self.assertAlmostEqual(bd.longitude, 77.2090)
        self.assertEqual(bd.iana_timezone, "Asia/Kolkata")
        self.assertEqual(bd.time_accuracy, "exact")
        self.assertEqual(bd.place_label, "New Delhi, India")

    def test_defaults_applied_when_optional_fields_absent(self):
        bd = build_birth_data(_VALID)  # no time_accuracy / place_label / fold
        self.assertEqual(bd.time_accuracy, "exact")
        self.assertIsNone(bd.place_label)
        self.assertEqual(bd.fold, 0)

    def test_impossible_calendar_date_raises_birthdataerror(self):
        # Feb 30 passes numeric range checks but is not a real date.
        with self.assertRaises(BirthDataError):
            build_birth_data(dict(_VALID, month=2, day=30))

    def test_out_of_range_latitude_raises_birthdataerror(self):
        # Enforced by BirthData.__post_init__ (the engine's own validation).
        with self.assertRaises(BirthDataError):
            build_birth_data(dict(_VALID, latitude=200.0))

    def test_bad_time_accuracy_raises_birthdataerror(self):
        with self.assertRaises(BirthDataError):
            build_birth_data(dict(_VALID, time_accuracy="wobbly"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
