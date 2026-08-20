"""PURE tier: engine-exception → HTTP error mapping (no web deps).

Verifies the taxonomy in ``app.errors.classify_engine_error``: each engine
exception maps to the right status and stable code; 4xx messages surface the
engine's user-facing text; and — critically — 5xx messages never leak the
underlying exception text (no stack traces, no paths).
"""

from __future__ import annotations

import unittest

import _support  # noqa: F401 — path bootstrap
from app import engine_bridge as eb
from app.errors import INTERNAL_ERROR, classify_engine_error

# exception instance -> (expected status, expected code)
_EXPECTED = [
    (eb.TimezoneResolutionError("unknown timezone 'Mars/Phobos'"), 422, "timezone_resolution_failed"),
    (eb.BirthDataError("latitude out of range: 200.0"), 422, "invalid_birth_data"),
    (eb.SwissEphemerisUnavailableError("pyswisseph is not installed at /x/y"), 503, "engine_unavailable"),
    (eb.EphemerisDataMissingError("no .se1 files under /opt/astrova/ephe"), 503, "ephemeris_data_missing"),
    (eb.SilentFallbackDetectedError("swe fell back to moshier"), 503, "ephemeris_precision_unavailable"),
    (eb.EphemerisCalculationError("swe.calc_ut returned -1"), 500, "calculation_failed"),
    (eb.ChartValidationError("ascendant invariant violated"), 500, "chart_validation_failed"),
    (eb.ReportContractError("envelope missing 'sections'"), 500, "report_contract_failed"),
    (eb.ConfigurationError("unknown ayanamsha 'foo'"), 500, "configuration_error"),
    (eb.AstrovaEphemerisError("some base error"), 500, "engine_error"),
]


class ClassifyEngineErrorTests(unittest.TestCase):
    def test_status_and_code_mapping(self):
        for exc, status, code in _EXPECTED:
            with self.subTest(exc=type(exc).__name__):
                api_error = classify_engine_error(exc)
                self.assertEqual(api_error.status_code, status)
                self.assertEqual(api_error.code, code)

    def test_4xx_messages_surface_engine_text(self):
        # Input errors carry helpful, engine-authored, user-facing text.
        for exc, status, _code in _EXPECTED:
            if status == 422:
                with self.subTest(exc=type(exc).__name__):
                    self.assertEqual(classify_engine_error(exc).message, str(exc))

    def test_5xx_messages_do_not_leak_exception_text(self):
        # Server errors must never echo internal detail (paths, etc.).
        for exc, status, _code in _EXPECTED:
            if status >= 500:
                with self.subTest(exc=type(exc).__name__):
                    self.assertNotIn(str(exc), classify_engine_error(exc).message)

    def test_error_body_shape(self):
        body = classify_engine_error(eb.BirthDataError("bad lat")).to_dict()
        self.assertEqual(set(body.keys()), {"error"})
        self.assertEqual(set(body["error"].keys()), {"code", "message"})

    def test_internal_error_constant(self):
        self.assertEqual(INTERNAL_ERROR.status_code, 500)
        self.assertEqual(INTERNAL_ERROR.code, "internal_error")


if __name__ == "__main__":
    unittest.main(verbosity=2)
