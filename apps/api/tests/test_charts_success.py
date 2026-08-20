"""HTTP tier: successful POST /api/v1/charts (requires fastapi + httpx).

Drives the full request path with an OFFLINE chart builder injected (no Swiss
Ephemeris), and includes the HTTP-level REGRESSION guard: the response body must
pass the engine's frozen ``report_contract.validate_report`` — i.e. the API
returns the engine's existing contract, unchanged.
"""

from __future__ import annotations

import unittest

import _support
from app import engine_bridge as eb  # VM-safe: no fastapi import

VALID_BIRTH = {
    "year": 1990, "month": 1, "day": 1, "hour": 12, "minute": 0, "second": 0,
    "latitude": 28.6139, "longitude": 77.2090, "iana_timezone": "Asia/Kolkata",
    "place_label": "New Delhi, India",
}


@unittest.skipUnless(_support.HAS_FASTAPI, "requires fastapi + httpx")
class ChartSuccessTests(unittest.TestCase):
    def setUp(self):
        self.app, self.client = _support.make_offline_client()

    def test_post_returns_200_and_valid_report_envelope(self):
        response = self.client.post("/api/v1/charts", json={"birth": VALID_BIRTH})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        # Shape is the engine's own envelope, returned verbatim.
        self.assertEqual(
            set(body.keys()),
            {"report_version", "conventions", "chart", "sections",
             "highlights", "verification"},
        )
        self.assertEqual(body["report_version"], eb.REPORT_VERSION)

    def test_response_body_passes_frozen_report_contract(self):
        # REGRESSION: the HTTP response stays compatible with the engine contract.
        response = self.client.post("/api/v1/charts", json={"birth": VALID_BIRTH})
        body = response.json()
        violations = eb.report_contract.validate_report(body)
        self.assertEqual(violations, [], f"contract violations: {violations}")

    def test_section_subset_is_honored(self):
        response = self.client.post(
            "/api/v1/charts",
            json={"birth": VALID_BIRTH, "options": {"sections": ["aspects", "dignities"]}},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            set(response.json()["sections"].keys()), {"aspects", "dignities"}
        )

    def test_response_is_json(self):
        response = self.client.post("/api/v1/charts", json={"birth": VALID_BIRTH})
        self.assertEqual(
            response.headers["content-type"].split(";")[0], "application/json"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
