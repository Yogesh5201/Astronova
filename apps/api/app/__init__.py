"""Astrova API — a thin, stateless HTTP layer over the deterministic engine.

This package deliberately contains **no astrology logic**. Every number the API
returns is produced by the existing ``astrova_ephemeris`` service
(``services/ephemeris/``); this layer only validates HTTP input, forwards it to
that engine, and returns the engine's existing report envelope unchanged.

See ``app.engine_bridge`` for the single seam that links to the engine.
"""

__all__ = ["__version__"]

# API-layer version. This is NOT the report contract version (that lives in the
# engine as ``report.REPORT_VERSION`` and is surfaced inside every response).
__version__ = "0.1.0"
