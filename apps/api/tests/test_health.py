"""HTTP tier: the /health endpoint (requires fastapi + httpx).

Skipped cleanly when FastAPI/httpx are absent (e.g. the sandbox); runs on a
machine where the API deps are installed.
"""

from __future__ import annotations

import unittest

import _support


@unittest.skipUnless(_support.HAS_FASTAPI, "requires fastapi + httpx")
class HealthEndpointTests(unittest.TestCase):
    def setUp(self):
        self.app, self.client = _support.make_offline_client()

    def test_health_returns_ok(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_is_json(self):
        response = self.client.get("/health")
        self.assertEqual(
            response.headers["content-type"].split(";")[0], "application/json"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
