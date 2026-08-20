#!/usr/bin/env python3
"""
Thin shim so the Shadbala (six-fold strength) report can be run directly from
the source tree:

    python scripts/shadbala_chart.py --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"

Options: --accuracy, --fold, --json. The real logic lives in
astrova_ephemeris.cli.shadbala (identical behavior via
`python -m astrova_ephemeris shadbala ...` or the installed `astrova-shadbala`).

HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are unavailable — every
position, house and speed comes from a REAL calculation, never a guess. Cheshta
consumes the true daily speed (Sun/Moon Cheshta is left None, not faked); Drik
and Ayana bala are deliberately NOT computed, so each total is reported as an
honest `complete: False`. Naisargika, Kendradi, Dig strong-houses and Uccha are
undisputed; the Saptavargaja scale, ojhayugma/drekkana, and the Kala sub-balas
are flagged for stage-1 independent cross-check. Rahu/Ketu are out of scope.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.cli import shadbala

if __name__ == "__main__":
    raise SystemExit(shadbala())
