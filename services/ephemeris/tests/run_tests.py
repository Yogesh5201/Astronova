#!/usr/bin/env python3
"""
Astrova ephemeris test runner (stdlib unittest only — no pip needed).

Discovers and runs every tests/test_*.py. The swisseph-free suites
(config, contract, julian, timezone, vedic_math, invariants) run anywhere.
The golden regression suite runs only when pyswisseph AND frozen_golden
fixtures are present; otherwise it reports as SKIPPED (never as passed).

Usage (from services/ephemeris/):
    python tests/run_tests.py            # normal
    python tests/run_tests.py -v         # verbose (shows individual skips)

Exit code is non-zero if any test fails or errors. Skips do not fail the run,
but the summary prints their reasons so an absent dependency is never mistaken
for success.
"""
from __future__ import annotations

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
# ROOT makes `astrova_ephemeris` importable; HERE makes the tests and the
# shared `_builders` helper importable by their bare module names.
sys.path.insert(0, ROOT)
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
        print("\nOFFLINE SUITES PASSED.")
        if result.skipped:
            print("Golden regression is pending a real Swiss Ephemeris run — "
                  "see reasons above.")
    else:
        print("\nTEST RUN FAILED.")
    print("=" * 68)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
