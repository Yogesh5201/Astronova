#!/usr/bin/env python3
"""
Thin shim so the composite natal report (the deterministic capstone) can be run
directly from the source tree:

    python scripts/report_chart.py --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"

Runs every applicable deterministic engine (vargas, aspects, dignities,
ashtakavarga, shadbala, yogas, and — with --with-transits — gochara) over ONE
chart and emits a single structured document plus an aggregated integrity block.
Options: --accuracy, --fold, --sections (subset), --vargas (e.g. D1,D9),
--node-aspects, --mangal-no-second, --include-nodes, --gochara-reference,
--with-transits (+ optional --transit-* overrides), --json for the FULL
structured document (the AI-layer contract) instead of the summary, and
--validate to check that document against the frozen report-envelope contract
(exit 3 on any violation). The real logic lives in astrova_ephemeris.cli.report
(identical behavior via `python -m astrova_ephemeris report ...` or the installed
`astrova-report`).

This is pure COMPOSITION — it adds NO astronomical data and NO interpretation;
each section is produced by an already-built, separately-verified engine and
keeps its own verification status (surfaced per section, never laundered into
looking settled). HARD-FAILS (exit 1) if Swiss Ephemeris or its data files are
unavailable — the underlying chart(s) come from a REAL calculation, never a
guess. A section whose engine cannot compute for this chart is reported as
unavailable with a reason, never fabricated, and does not abort the rest.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.cli import report

if __name__ == "__main__":
    raise SystemExit(report())
