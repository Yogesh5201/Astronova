"""
`python -m astrova_ephemeris <command>` dispatcher, and the target for the
declared console-script entry points (astrova-verify / astrova-inspect /
astrova-dasha / astrova-varga / astrova-aspects / astrova-dignities /
astrova-ashtakavarga / astrova-gochara / astrova-shadbala / astrova-yogas /
astrova-report).

    python -m astrova_ephemeris verify
    python -m astrova_ephemeris inspect --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata
    python -m astrova_ephemeris dasha --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata
    python -m astrova_ephemeris varga --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --varga D9
    python -m astrova_ephemeris aspects --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata
    python -m astrova_ephemeris dignities --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata
    python -m astrova_ephemeris ashtakavarga --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata
    python -m astrova_ephemeris gochara --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata   # transit defaults to now
    python -m astrova_ephemeris shadbala --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata
    python -m astrova_ephemeris yogas --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata
    python -m astrova_ephemeris report --date 1990-01-01 --time 12:00 \
        --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata   # add --with-transits / --json

`verify`, `inspect`, `dasha`, `varga`, `aspects`, `dignities`, `ashtakavarga`,
`gochara`, `shadbala`, `yogas` and `report` are re-exported from cli so
setuptools can bind the entry points to `astrova_ephemeris.__main__:verify` /
`:inspect` / `:dasha` / `:varga` / `:aspects` / `:dignities` / `:ashtakavarga` /
`:gochara` / `:shadbala` / `:yogas` / `:report`.
"""
from __future__ import annotations

import sys

from .cli import (  # noqa: F401  (re-exported for entry points)
    verify, inspect, dasha, varga, aspects, dignities, ashtakavarga, gochara,
    shadbala, yogas, report,
)

_COMMANDS = {"verify": verify, "inspect": inspect, "dasha": dasha,
             "varga": varga, "aspects": aspects, "dignities": dignities,
             "ashtakavarga": ashtakavarga, "gochara": gochara,
             "shadbala": shadbala, "yogas": yogas, "report": report}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print("usage: python -m astrova_ephemeris "
              "{verify|inspect|dasha|varga|aspects|dignities|ashtakavarga|gochara|shadbala|yogas|report} [args...]")
        print("  verify       run a real Swiss Ephemeris smoke test (hard-fail)")
        print("  inspect      dump the full pipeline for a birth (hard-fail)")
        print("  dasha        print the Vimshottari dasha timeline for a birth (hard-fail)")
        print("  varga        print divisional-chart (Shodasavarga) placements (hard-fail)")
        print("  aspects      print graha drishti (planetary aspects) for a birth (hard-fail)")
        print("  dignities    print classical dignities & relationships for a birth (hard-fail)")
        print("  ashtakavarga print the Ashtakavarga bindu tables (BAV + SAV) (hard-fail)")
        print("  gochara      print the Gochara transit report vs a natal chart (hard-fail)")
        print("  shadbala     print the six-fold planetary strength (Shadbala) report (hard-fail)")
        print("  yogas        print classical yoga/dosha PATTERN detection (presence only) (hard-fail)")
        print("  report       print the composite natal report — every engine over one chart (hard-fail)")
        return 0 if argv else 2

    cmd, rest = argv[0], argv[1:]
    if cmd not in _COMMANDS:
        print(f"unknown command {cmd!r}; expected one of {sorted(_COMMANDS)}", file=sys.stderr)
        return 2
    return _COMMANDS[cmd](rest)


if __name__ == "__main__":
    raise SystemExit(main())
