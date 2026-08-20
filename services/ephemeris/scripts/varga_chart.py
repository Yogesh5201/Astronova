#!/usr/bin/env python3
"""
Thin shim so the divisional-chart (Shodasavarga) placements can be run directly
from the source tree:

    python scripts/varga_chart.py --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi" --varga D9

Optional: --varga {D1..D60} (default D9 Navamsa), --all (all sixteen vargas for
every body), --json (machine-readable output).

The real logic lives in astrova_ephemeris.cli.varga (identical behavior via
`python -m astrova_ephemeris varga ...` or the installed `astrova-varga`).
HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable — every
varga sign is derived from a REAL longitude, never a guess. Note: varga SIGN
rules are documented Parashari algorithms that still require stage-1 independent
cross-check against trusted Jyotish software before production trust.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.cli import varga

if __name__ == "__main__":
    raise SystemExit(varga())
