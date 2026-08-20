#!/usr/bin/env python3
"""
Thin shim so the Gochara (transits) report can be run directly from the source
tree:

    python scripts/gochara_chart.py --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"

By default the transit moment is *now* at the natal location/timezone; override
with --transit-date / --transit-time / --transit-tz / --transit-lat /
--transit-lon. Other options: --reference {moon,ascendant} (default moon),
--no-vedha, --no-ashtakavarga, --json.

The real logic lives in astrova_ephemeris.cli.gochara (identical behavior via
`python -m astrova_ephemeris gochara ...` or the installed `astrova-gochara`).
HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable — BOTH
the natal reference and the transit positions come from REAL calculations, never
a guess. The transit-house count is undisputed, but the favorable-house and
(especially) Vedha tables are flagged for stage-1 independent cross-check;
Rahu/Ketu get a transit house but no verdict (disputed).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.cli import gochara

if __name__ == "__main__":
    raise SystemExit(gochara())
