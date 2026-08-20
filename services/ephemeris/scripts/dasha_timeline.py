#!/usr/bin/env python3
"""
Thin shim so the Vimshottari dasha timeline can be run directly from the source
tree:

    python scripts/dasha_timeline.py --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"

Optional: --levels {1,2,3} (default 3), --at YYYY-MM-DD (active period on that
date; default today), --json (emit the full StructuredChart incl. dashas).

The real logic lives in astrova_ephemeris.cli.dasha (identical behavior via
`python -m astrova_ephemeris dasha ...` or the installed `astrova-dasha`).
HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable — the
Moon's longitude must come from a real calculation, never a guess.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.cli import dasha

if __name__ == "__main__":
    raise SystemExit(dasha())
