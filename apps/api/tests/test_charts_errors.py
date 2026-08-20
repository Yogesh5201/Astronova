"""HTTP tier: engine-error → HTTP mapping through the full route (requires fastapi).

Injects a calculator that raises specific engine exceptions and asserts the API
converts them into the right HTTP status and stable error code — and, crucially,
that 5xx responses do **not** leak the underlying exception text (no paths, no
stack traces). This exercises the exception handlers end to end over HTTP.
"""

from __future__ import annotations

import unittest

import _support
from app import engine_bridge as eb  # VM-safe: no fastapi import

VALID_BIRTH = {
    "year": 1990, "month": 1, "day": 1, "hour": 12, "minute": 0, "second": 0,
    "latitude": 28.6139, "longitude": 77.2090, "iana_timezone": "Asia/Kolkata",
}

# A secret-looking string embedded in the raised exceptions; it must never appear
# in a 5xx response body.
_LEAK_MARKER = "/opt/secret/ephe/path"


def _raising_calculator(exc):
    def _calc(birth, *, config=None, dasha_levels=2):
        raise exc
    return _calc


@unittest.skipUnless(_support.HAS_FASTAPI, "requires fastapi + httpx")
class ChartEngineErrorTests(unittest.TestCase):
    def _post_with_error(self, exc):
        _app, client = _support.make_client(_raising_calculator(exc))
        return client.post("/api/v1/charts", json={"birth": VALID_BIRTH})

    def _assert_no_leak(self, response):
        self.assertNotIn(_LEAK_MARKER, response.text)

    def test_engine_unavailable_maps_to_503(self):
        response = self._post_with_error(
            eb.SwissEphemerisUnavailableError(f"pyswisseph missing at {_LEAK_MARKER}")
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "engine_unavailable")
        self._assert_no_leak(response)

    def test_data_missing_maps_to_503(self):
        response = self._post_with_error(
            eb.EphemerisDataMissingError(f"no .se1 files under {_LEAK_MARKER}")
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "ephemeris_data_missing")
        self._assert_no_leak(response)

    def test_calculation_failure_maps_to_500(self):
        response = self._post_with_error(
            eb.EphemerisCalculationError(f"swe.calc_ut failed near {_LEAK_MARKER}")
        )
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["error"]["code"], "calculation_failed")
        self._assert_no_leak(response)

    def test_error_body_has_uniform_shape(self):
        response = self._post_with_error(
            eb.SwissEphemerisUnavailableError("x")
        )
        error = response.json()["error"]
        self.assertIn("code", error)
        self.assertIn("message", error)


if __name__ == "__main__":
    unittest.main(verbosity=2)
