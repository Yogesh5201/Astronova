#!/usr/bin/env python3
"""
Thin shim so the Ashtakavarga (bindu / benefic-point) tables can be run directly
from the source tree:

    python scripts/ashtakavarga_chart.py --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"

Optional: --json (machine-readable output).

The real logic lives in astrova_ephemeris.cli.ashtakavarga (identical behavior
via `python -m astrova_ephemeris ashtakavarga ...` or the installed
`astrova-ashtakavarga`). HARD-FAILS (exit 1) if Swiss Ephemeris or its data
files are unavailable — every contributor's sign is derived from a REAL
longitude, never a guess. The per-planet BAV totals (48/49/39/54/56/52/39 = 337)
are a classical invariant asserted in the engine, but the individual benefic-
place cells are flagged for stage-1 independent cross-check, and the shodhana/
Kakshya reductions are out of scope.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.cli import ashtakavarga

if __name__ == "__main__":
    raise SystemExit(ashtakavarga())
