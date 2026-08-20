#!/usr/bin/env python3
"""
Thin shim so the debug inspector can be run directly from the source tree:

    python scripts/inspect_chart.py --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi" --json

The real logic lives in astrova_ephemeris.cli.inspect (identical behavior via
`python -m astrova_ephemeris inspect ...` or the installed `astrova-inspect`).
HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.cli import inspect

if __name__ == "__main__":
    raise SystemExit(inspect())
