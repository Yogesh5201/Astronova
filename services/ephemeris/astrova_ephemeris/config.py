"""
Calculation configuration for Astrova.

This module is intentionally FREE of any Swiss Ephemeris import so it can be
loaded and unit-tested without the native dependency. Human-readable option
names (e.g. "lahiri", "whole_sign") are resolved to Swiss Ephemeris constants
lazily inside `engine.py`.

Every generated chart stores a snapshot of this configuration so results are
fully reproducible (Astrova requirement #11 / #31).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, asdict
from typing import Dict

from .errors import ConfigurationError

# --- Allowed option vocabularies (validated; never silently coerced) --------

EPHEMERIS_MODES = ("swieph", "moshier", "jpl")

# Ayanamsha names Astrova exposes -> resolved to swe.SIDM_* in engine.py.
# Astrova's documented default is Lahiri / Chitrapaksha.
AYANAMSHAS = ("lahiri", "raman", "krishnamurti", "fagan_bradley", "true_chitra")

NODE_TYPES = ("mean", "true")

# House-system names -> single-letter Swiss Ephemeris codes (resolved in engine).
HOUSE_SYSTEMS: Dict[str, str] = {
    "whole_sign": "W",
    "equal": "E",
    "placidus": "P",
    "koch": "K",
    "regiomontanus": "R",
    "campanus": "C",
    "porphyry": "O",
    "sripati": "O",  # Porphyry-based; documented approximation
}


@dataclass(frozen=True)
class CalculationConfig:
    """Immutable, reproducible snapshot of the calculation conventions."""

    zodiac: str = "sidereal"           # Astrova is sidereal-only at launch
    ayanamsha: str = "lahiri"          # Lahiri / Chitrapaksha
    node_type: str = "mean"            # Rahu = Mean Node; Ketu = Rahu + 180
    house_system: str = "whole_sign"   # Vedic default
    ephemeris_mode: str = "swieph"     # official .se1 data files

    def __post_init__(self) -> None:
        if self.zodiac != "sidereal":
            raise ConfigurationError(
                f"Astrova launch supports only the sidereal zodiac, got {self.zodiac!r}."
            )
        if self.ayanamsha not in AYANAMSHAS:
            raise ConfigurationError(
                f"Unknown ayanamsha {self.ayanamsha!r}. Allowed: {AYANAMSHAS}"
            )
        if self.node_type not in NODE_TYPES:
            raise ConfigurationError(
                f"Unknown node_type {self.node_type!r}. Allowed: {NODE_TYPES}"
            )
        if self.house_system not in HOUSE_SYSTEMS:
            raise ConfigurationError(
                f"Unknown house_system {self.house_system!r}. Allowed: {tuple(HOUSE_SYSTEMS)}"
            )
        if self.ephemeris_mode not in EPHEMERIS_MODES:
            raise ConfigurationError(
                f"Unknown ephemeris_mode {self.ephemeris_mode!r}. Allowed: {EPHEMERIS_MODES}"
            )

    @property
    def house_system_code(self) -> str:
        """Single-letter Swiss Ephemeris house-system code (e.g. 'W')."""
        return HOUSE_SYSTEMS[self.house_system]

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_env(cls) -> "CalculationConfig":
        """Build config from ASTROVA_* environment variables (see .env.example)."""
        return cls(
            zodiac="sidereal",
            ayanamsha=os.environ.get("ASTROVA_AYANAMSHA", "lahiri").strip().lower(),
            node_type=os.environ.get("ASTROVA_NODE_TYPE", "mean").strip().lower(),
            house_system=os.environ.get("ASTROVA_HOUSE_SYSTEM", "whole_sign").strip().lower(),
            ephemeris_mode=os.environ.get("ASTROVA_EPHEMERIS_MODE", "swieph").strip().lower(),
        )


def ephe_path_from_env() -> str:
    """Folder containing the .se1 data files (empty string if unset)."""
    return os.environ.get("ASTROVA_EPHE_PATH", "").strip()
