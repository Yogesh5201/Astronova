"""INTEGRATION tier: the full route through the REAL engine.

Requires both FastAPI and the Swiss Ephemeris binding (``pyswisseph``). It uses
``moshier`` mode (Swiss Ephemeris' built-in analytic ephemeris), which needs the
binding but **not** the ``.se1`` data files, so the end-to-end path can be proven
on any machine with ``pyswisseph`` installed. No calculator override here — this
drives the actual ``calculate_chart``.
"""

from __future__ import annotations

import os
import unittest

import _support
from app import engine_bridge as eb  # VM-safe: no fastapi import

# The engine's documented reference birth (New Delhi, 1990-01-01 12:00 IST).
REFERENCE_BIRTH = {
    "year": 1990, "month": 1, "day": 1, "hour": 12, "minute": 0, "second": 0,
    "latitude": 28.6139, "longitude": 77.2090, "iana_timezone": "Asia/Kolkata",
    "place_label": "New Delhi, India",
}


@unittest.skipUnless(
    _support.HAS_FASTAPI and _support.HAS_SWISSEPH,
    "requires fastapi + httpx + pyswisseph",
)
class ChartIntegrationTests(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from app.main import create_app

        # Force moshier mode so no .se1 data files are required for this test.
        self._prev_mode = os.environ.get("ASTROVA_EPHEMERIS_MODE")
        os.environ["ASTROVA_EPHEMERIS_MODE"] = "moshier"
        # No dependency override: exercise the real engine.
        self.client = TestClient(create_app())

    def tearDown(self):
        if self._prev_mode is None:
            os.environ.pop("ASTROVA_EPHEMERIS_MODE", None)
        else:
            os.environ["ASTROVA_EPHEMERIS_MODE"] = self._prev_mode

    def test_real_engine_end_to_end_is_contract_valid(self):
        response = self.client.post("/api/v1/charts", json={"birth": REFERENCE_BIRTH})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["report_version"], eb.REPORT_VERSION)
        # The response must satisfy the engine's frozen contract.
        self.assertEqual(eb.report_contract.validate_report(body), [])
        # A real 12-body chart carries a populated ascendant and planet list.
        self.assertIn("ascendant", body["chart"])
        self.assertTrue(len(body["chart"]["planets"]) >= 7)


if __name__ == "__main__":
    unittest.main(verbosity=2)
