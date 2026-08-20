#!/usr/bin/env python3
"""
Thin shim so the graha drishti (planetary aspects) can be run directly from the
source tree:

    python scripts/aspects_chart.py --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"

Optional: --nodes {seventh_only,five_seven_nine,none} (default seventh_only, the
disputed Rahu/Ketu convention), --json (machine-readable output).

The real logic lives in astrova_ephemeris.cli.aspects (identical behavior via
`python -m astrova_ephemeris aspects ...` or the installed `astrova-aspects`).
HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable — every
sign position is derived from a REAL longitude, never a guess. Note: the Mars/
Jupiter/Saturn special aspects and the universal 7th are undisputed classical
rules; the nodal aspect convention is flagged for expert review.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.cli import aspects

if __name__ == "__main__":
    raise SystemExit(aspects())
