"""HTTP tier: request validation for POST /api/v1/charts (requires fastapi + httpx).

Covers both pydantic-level validation (missing/out-of-range/unknown fields →
422 ``validation_error``) and the engine-level input check that pydantic ranges
cannot express — an impossible calendar date → 422 ``invalid_birth_data`` — which
also exercises the engine-exception → HTTP handler through the full request path.
The offline calculator is injected but is never reached for these cases, so no
Swiss Ephemeris is required.
"""

from __future__ import annotations

import unittest

import _support

VALID_BIRTH = {
    "year": 1990, "month": 1, "day": 1, "hour": 12, "minute": 0, "second": 0,
    "latitude": 28.6139, "longitude": 77.2090, "iana_timezone": "Asia/Kolkata",
}


@unittest.skipUnless(_support.HAS_FASTAPI, "requires fastapi + httpx")
class ChartValidationTests(unittest.TestCase):
    def setUp(self):
        self.app, self.client = _support.make_offline_client()

    def _post(self, body):
        return self.client.post("/api/v1/charts", json=body)

    def _code(self, response):
        return response.json()["error"]["code"]

    def test_empty_body_is_422(self):
        response = self._post({})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self._code(response), "validation_error")
        # Uniform error envelope with per-field details.
        self.assertIn("details", response.json()["error"])

    def test_missing_required_birth_field_is_422(self):
        birth = {k: v for k, v in VALID_BIRTH.items() if k != "year"}
        response = self._post({"birth": birth})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self._code(response), "validation_error")

    def test_latitude_out_of_range_is_422(self):
        response = self._post({"birth": dict(VALID_BIRTH, latitude=200.0)})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self._code(response), "validation_error")

    def test_unknown_field_is_rejected(self):
        response = self._post({"birth": dict(VALID_BIRTH, surprise="x")})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self._code(response), "validation_error")

    def test_invalid_node_aspects_is_422(self):
        response = self._post(
            {"birth": VALID_BIRTH, "options": {"node_aspects": "bogus"}}
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self._code(response), "validation_error")

    def test_unknown_section_is_422(self):
        response = self._post(
            {"birth": VALID_BIRTH, "options": {"sections": ["nope"]}}
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self._code(response), "validation_error")

    def test_unknown_varga_is_422(self):
        response = self._post(
            {"birth": VALID_BIRTH, "options": {"vargas": ["D99"]}}
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self._code(response), "validation_error")

    def test_impossible_calendar_date_maps_to_invalid_birth_data(self):
        # Feb 30 passes field ranges; the engine's BirthDataError surfaces as a
        # clean 422 (not a 500) via the exception handler.
        response = self._post({"birth": dict(VALID_BIRTH, month=2, day=30)})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self._code(response), "invalid_birth_data")


if __name__ == "__main__":
    unittest.main(verbosity=2)
