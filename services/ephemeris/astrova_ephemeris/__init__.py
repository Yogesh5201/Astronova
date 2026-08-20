"""
Astrova ephemeris service — authoritative astronomical calculation layer.

IMPORTANT: importing this package does NOT import Swiss Ephemeris. The native
engine lives in `astrova_ephemeris.engine` / `.service` and is imported only
when you actually calculate a chart. This keeps the pure, offline-testable
layers (config, contract, timezone, julian, vedic_math, invariants) usable
without the native dependency.
"""

from __future__ import annotations

from .errors import (
    AstrovaEphemerisError,
    SwissEphemerisUnavailableError,
    EphemerisDataMissingError,
    SilentFallbackDetectedError,
    EphemerisCalculationError,
    BirthDataError,
    TimezoneResolutionError,
    ChartValidationError,
    ConfigurationError,
)
from .config import CalculationConfig, ephe_path_from_env
from .contract import BirthData, StructuredChart
from . import vedic_math, timezone, julian, invariants, bodies

__all__ = [
    "AstrovaEphemerisError",
    "SwissEphemerisUnavailableError",
    "EphemerisDataMissingError",
    "SilentFallbackDetectedError",
    "EphemerisCalculationError",
    "BirthDataError",
    "TimezoneResolutionError",
    "ChartValidationError",
    "ConfigurationError",
    "CalculationConfig",
    "ephe_path_from_env",
    "BirthData",
    "StructuredChart",
    "vedic_math",
    "timezone",
    "julian",
    "invariants",
    "bodies",
]

__version__ = "0.1.0"
