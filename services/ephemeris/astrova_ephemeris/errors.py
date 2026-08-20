"""
Astrova ephemeris service — exception hierarchy.

Design principle (per Astrova requirements #14/#15):
    The engine NEVER fabricates, mocks, or silently approximates astronomical
    data. Any condition that would compromise correctness raises a specific
    exception and stops. Callers must handle failure explicitly; there is no
    "best effort" degraded result.
"""

from __future__ import annotations


class AstrovaEphemerisError(Exception):
    """Base class for every ephemeris-service failure."""


class SwissEphemerisUnavailableError(AstrovaEphemerisError):
    """
    The `pyswisseph` binding (and therefore the Swiss Ephemeris C library) could
    not be imported. The service cannot produce astronomical data. Report the
    dependency; do NOT substitute another engine or fabricate values.
    """


class EphemerisDataMissingError(AstrovaEphemerisError):
    """
    Swiss Ephemeris data files (.se1) were requested (swieph/jpl mode) but were
    not found on the configured path. Raised INSTEAD of silently falling back to
    the lower-precision Moshier model.
    """


class SilentFallbackDetectedError(AstrovaEphemerisError):
    """
    A calculation was requested in `swieph` mode but Swiss Ephemeris reported it
    actually used the Moshier model (data files missing/incomplete). We refuse
    silent precision changes and fail loudly.
    """


class EphemerisCalculationError(AstrovaEphemerisError):
    """A specific Swiss Ephemeris call failed or returned an error flag."""


class BirthDataError(AstrovaEphemerisError):
    """Invalid or insufficient birth data (bad date/time, unknown timezone...)."""


class TimezoneResolutionError(BirthDataError):
    """The supplied IANA timezone could not be resolved (missing tzdata?)."""


class ChartValidationError(AstrovaEphemerisError):
    """A computed chart failed an invariant check (see invariants.py)."""


class ReportContractError(AstrovaEphemerisError):
    """
    A composite report failed its envelope contract (see report_contract.py).

    Raised by `report_contract.assert_valid_report` when the structure emitted by
    `service.full_report` does not match the frozen, versioned report envelope.
    This is an INTERNAL consistency failure (the deterministic layer promised a
    shape it did not deliver), not a bad-input condition — it must never be hidden
    or worked around by loosening the contract to make output pass.
    """


class ConfigurationError(AstrovaEphemerisError):
    """The calculation configuration is invalid or internally inconsistent."""
