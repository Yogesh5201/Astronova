"""Shared test support: path bootstrap, dependency probes, and an OFFLINE client.

Underscore-prefixed so the ``test_*.py`` discovery pattern ignores it. Importing
this module makes both the ``app`` package and the engine's ``_builders`` helper
importable, and exposes:

* ``build_valid_chart`` — the engine's pure, no-swisseph chart builder.
* ``build_birth_data`` / ``compute_report`` — the API's FastAPI-free adapters.
* ``HAS_FASTAPI`` / ``HAS_SWISSEPH`` — probes (via ``find_spec``, no import) used
  to gate the HTTP and integration tiers.
* ``make_offline_client`` — build the real app but inject an offline chart
  builder so the full route runs without Swiss Ephemeris. FastAPI is imported
  lazily *inside* this function so pure-tier tests import cleanly when FastAPI is
  absent.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent        # apps/api/tests
_API_ROOT = _HERE.parent                        # apps/api
if str(_API_ROOT) not in sys.path:
    sys.path.insert(0, str(_API_ROOT))

# Importing engine_bridge also inserts the engine root onto sys.path.
from app.engine_bridge import ENGINE_ROOT  # noqa: E402
from app.services.astrology import build_birth_data, compute_report  # noqa: E402,F401

# The engine's shared offline chart builder lives in its tests/ dir. We load it
# by explicit file path rather than putting that directory on sys.path — the
# engine's tests/ contains modules named test_report_contract.py, test_report.py,
# etc., which would otherwise shadow this suite's own test modules during
# unittest discovery.
_ENGINE_TESTS = ENGINE_ROOT / "tests"


def _load_isolated(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    if spec is None or spec.loader is None:  # pragma: no cover - defensive
        raise ImportError(f"cannot load {module_name} from {file_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_builders = _load_isolated("astrova_engine_builders", _ENGINE_TESTS / "_builders.py")
build_valid_chart = _builders.build_valid_chart  # noqa: F401


def _installed(module_name: str) -> bool:
    """True if a module is importable, without importing it."""
    try:
        return importlib.util.find_spec(module_name) is not None
    except (ImportError, ValueError):
        return False


HAS_FASTAPI = _installed("fastapi") and _installed("httpx")
HAS_SWISSEPH = _installed("swisseph")


def offline_calculator(birth, *, config=None, dasha_levels=2):
    """A drop-in for the engine's calculate_chart that needs no Swiss Ephemeris.

    Returns a fixed, deterministic chart regardless of the birth input — enough
    to exercise the full API request path (validation → calculator → report →
    contract) without the native binding. The engine's real numbers are proven
    by the engine's own suite and by the integration tier.
    """
    return build_valid_chart()


def make_client(calculator):
    """Build the app with ``calculator`` injected; return ``(app, TestClient)``.

    Imports FastAPI lazily so this module stays importable when FastAPI is not
    installed (the pure tier depends on that).
    """
    from fastapi.testclient import TestClient
    from app.main import create_app
    from app.services.astrology import get_calculator

    app = create_app()
    app.dependency_overrides[get_calculator] = lambda: calculator
    return app, TestClient(app)


def make_offline_client():
    """Build the app with the OFFLINE chart builder injected (no Swiss Ephemeris)."""
    return make_client(offline_calculator)
