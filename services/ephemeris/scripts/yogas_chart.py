#!/usr/bin/env python3
"""
Thin shim so the classical yoga/dosha PATTERN report can be run directly from
the source tree:

    python scripts/yogas_chart.py --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"

Options: --accuracy, --fold, --mangal-no-second, --include-nodes, --json. The
real logic lives in astrova_ephemeris.cli.yogas (identical behavior via
`python -m astrova_ephemeris yogas ...` or the installed `astrova-yogas`).

Detects the STRUCTURAL presence of named classical combinations only — it never
interprets what a pattern means for a person (interpretation is the reviewed
rule/AI layer). HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are
unavailable — every sign, house and node longitude comes from a REAL
calculation, never a guess; the Moon and any present Mahapurusha graha's house
are required, never fabricated. The undisputed tier (kendra houses, the
Mahapurusha map, sign lordship) is asserted at import; the convention-flagged
detectors (Mangal house set/reference, node inclusion, Kaal-Sarp validity, Adhi
strictness) await stage-1 independent cross-check. Raja/Dhana yogas,
Neecha-Bhanga and Sade Sati are DEFERRED, never faked.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.cli import yogas

if __name__ == "__main__":
    raise SystemExit(yogas())
