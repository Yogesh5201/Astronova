#!/usr/bin/env python3
"""
Thin shim so the verification can be run directly from the source tree:

    python scripts/verify_engine.py

The real logic lives in astrova_ephemeris.cli.verify (so it behaves identically
whether run here, as `python -m astrova_ephemeris verify`, or as the installed
`astrova-verify` console script). HARD-FAILS if Swiss Ephemeris is unavailable.

Exit codes: 0 success | 2 swisseph missing | 3 data missing |
            4 silent fallback | 5 calc/invariant failure
"""
from __future__ import annotations

import os
import sys

# Make the package importable when run as a bare script from anywhere.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.cli import verify

if __name__ == "__main__":
    raise SystemExit(verify())
