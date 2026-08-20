"""The single seam between the API and the deterministic astrology engine.

Every other module in this package reaches the engine **only** through here, so
there is exactly one place that knows where the engine lives and what it exports.

Design rules honored by this module:

* It does **not** import Swiss Ephemeris. Importing ``astrova_ephemeris`` (and
  its ``service`` module) is deliberately native-dependency-free; the Swiss
  Ephemeris binding is loaded lazily only when a chart is actually calculated
  (see the engine's ARCHITECTURE.md, §3). That is what lets the API's
  report-composition and validation paths be imported and unit-tested with no
  native dependency present.
* It re-exports the engine's public surface **verbatim** — the report envelope,
  its frozen contract, the birth-data contract, the error taxonomy, and the
  option vocabularies. The API adds no competing types.
"""

from __future__ import annotations

import sys
from pathlib import Path

__all__ = [
    "ENGINE_ROOT",
    # engine modules
    "service",
    "errors",
    "report",
    "report_contract",
    # contract / config types
    "BirthData",
    "CalculationConfig",
    # option vocabularies (authoritative — used to validate requests)
    "DERIVED_SECTIONS",
    "REPORT_VERSION",
    "SHODASAVARGA",
    "NODE_ASPECT_CHOICES",
    "DEFAULT_NODE_ASPECTS",
    # error taxonomy (re-exported for HTTP mapping)
    "AstrovaEphemerisError",
    "SwissEphemerisUnavailableError",
    "EphemerisDataMissingError",
    "SilentFallbackDetectedError",
    "EphemerisCalculationError",
    "BirthDataError",
    "TimezoneResolutionError",
    "ChartValidationError",
    "ReportContractError",
    "ConfigurationError",
]


def _locate_engine_root() -> Path:
    """Find ``services/ephemeris`` by walking up from this file.

    Walking up (rather than hard-coding ``parents[3]``) keeps the link intact if
    the API package is ever moved within the monorepo. We require the actual
    ``astrova_ephemeris`` package to be present so we fail loudly and early
    rather than silently importing the wrong thing.
    """
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "services" / "ephemeris"
        if (candidate / "astrova_ephemeris").is_dir():
            return candidate
    raise ImportError(
        "Astrova API could not locate the astrology engine. Expected to find "
        "'services/ephemeris/astrova_ephemeris' in a parent directory of "
        f"{here}. The API is a thin layer over that engine and cannot run "
        "without it."
    )


ENGINE_ROOT = _locate_engine_root()
if str(ENGINE_ROOT) not in sys.path:
    # Prepend so the engine's own package always wins name resolution.
    sys.path.insert(0, str(ENGINE_ROOT))

# --- Import the engine's public surface. None of these import Swiss Ephemeris. -
from astrova_ephemeris import service  # noqa: E402
from astrova_ephemeris import errors  # noqa: E402
from astrova_ephemeris import report  # noqa: E402
from astrova_ephemeris import report_contract  # noqa: E402
from astrova_ephemeris.contract import BirthData  # noqa: E402
from astrova_ephemeris.config import CalculationConfig  # noqa: E402
from astrova_ephemeris.report import DERIVED_SECTIONS, REPORT_VERSION  # noqa: E402
from astrova_ephemeris.vargas import SHODASAVARGA  # noqa: E402
from astrova_ephemeris.aspects import (  # noqa: E402
    DEFAULT_NODE_ASPECTS,
    NODE_ASPECT_EXTRA,
)

# The engine's error taxonomy, re-exported so HTTP mapping never reaches into
# the engine package directly.
from astrova_ephemeris.errors import (  # noqa: E402
    AstrovaEphemerisError,
    SwissEphemerisUnavailableError,
    EphemerisDataMissingError,
    SilentFallbackDetectedError,
    EphemerisCalculationError,
    BirthDataError,
    TimezoneResolutionError,
    ChartValidationError,
    ReportContractError,
    ConfigurationError,
)

# Authoritative, sorted list of valid node-aspect option keys (for request
# validation and OpenAPI docs). Derived from the engine, never hard-coded here.
NODE_ASPECT_CHOICES = tuple(sorted(NODE_ASPECT_EXTRA))
