#!/usr/bin/env python3
"""
Astrova API test runner (stdlib unittest only — no pytest, mirrors the engine's
tests/run_tests.py).

Discovers and runs every tests/test_*.py. The tiers are dependency-gated and skip
cleanly when a dependency is absent (skips are reported, never counted as passes
or failures):

  * PURE (runs anywhere): birth-data mapping, engine-error → HTTP mapping, and the
    report-composition + report-contract regression check.
  * HTTP (needs fastapi + httpx): the /health and /api/v1/charts routes, driven
    through Starlette's TestClient with an OFFLINE chart builder injected.
  * INTEGRATION (needs fastapi + pyswisseph): the full route through the REAL
    engine.

Usage (from apps/api/):
    python tests/run_tests.py            # normal
    python tests/run_tests.py -v         # verbose (shows individual skips)

Exit code is non-zero if any test fails or errors. Skips do not fail the run.
"""
from __future__ import annotations

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
API_ROOT = os.path.abspath(os.path.join(HERE, ".."))
# API_ROOT makes the `app` package importable; HERE makes the tests and the
# shared `_support` helper importable by their bare module names. (`_support`
# in turn puts the engine and its `_builders` helper on the path.)
sys.path.insert(0, API_ROOT)
sys.path.insert(0, HERE)


def main() -> int:
    verbosity = 2 if ("-v" in sys.argv or "--verbose" in sys.argv) else 1
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=HERE, pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=verbosity).run(suite)

    print("\n" + "=" * 68)
    print(f"ran={result.testsRun}  failures={len(result.failures)}  "
          f"errors={len(result.errors)}  skipped={len(result.skipped)}")
    if result.skipped:
        print("\nSKIPPED (NOT passed) — reasons:")
        seen = set()
        for _test, reason in result.skipped:
            if reason not in seen:
                print(f"  - {reason}")
                seen.add(reason)
    if result.wasSuccessful():
        print("\nAPI SUITES PASSED.")
        if result.skipped:
            print("HTTP / real-engine tiers were skipped for absent deps — "
                  "install fastapi/httpx (and pyswisseph) to run them.")
    else:
        print("\nTEST RUN FAILED.")
    print("=" * 68)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
