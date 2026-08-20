#!/usr/bin/env python3
"""
Thin shim so the classical dignities & relationships can be run directly from
the source tree:

    python scripts/dignities_chart.py --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"

Optional: --json (machine-readable output).

The real logic lives in astrova_ephemeris.cli.dignities (identical behavior via
`python -m astrova_ephemeris dignities ...` or the installed `astrova-dignities`).
HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable — every
sign position is derived from a REAL longitude, never a guess. Restricted to the
seven classical grahas; Rahu/Ketu dignities are disputed and excluded. The
exaltation/debilitation/own/moolatrikona SIGNS are undisputed classical rules,
but the moolatrikona degree boundaries and any nodal handling are flagged for
expert review.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.cli import dignities

if __name__ == "__main__":
    raise SystemExit(dignities())
