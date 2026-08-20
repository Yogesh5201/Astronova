"""Runtime configuration for the API layer.

Deliberately plain ``os.environ`` + a frozen dataclass — no pydantic-settings,
no config files, no secrets. The API is stateless and has nothing to configure
beyond presentation metadata and CORS. Engine behavior (ayanamsha, house system,
ephemeris data path, …) is configured on the **engine** side via its own
``ASTROVA_*`` environment variables (see ``CalculationConfig.from_env`` and
``services/ephemeris/README.md``); the API does not duplicate or override that.

Keeping this module free of pydantic/FastAPI imports means it can be imported and
tested with no third-party dependency present.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List, Tuple

# The URL prefix for the versioned chart API. Health lives outside it, at /health.
API_V1_PREFIX = "/api/v1"


def _split_origins(raw: str) -> List[str]:
    """Parse a comma-separated CORS origin list from the environment."""
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    """Immutable API settings, populated from the environment via ``from_env``."""

    title: str = "Astrova API"
    version: str = "0.1.0"
    description: str = (
        "A thin, stateless HTTP layer over Astrova's deterministic Vedic "
        "astrology engine. Every value returned is computed by the engine; this "
        "API performs no astrology calculations of its own."
    )

    # CORS. Development default is permissive ('*') to keep local app work
    # frictionless; set ASTROVA_API_CORS_ORIGINS to a comma-separated allowlist
    # in production. Credentials are OFF (the API is stateless and uses no
    # cookies/auth), which is also what makes a '*' origin valid in browsers.
    cors_origins: Tuple[str, ...] = ("*",)
    cors_allow_credentials: bool = False

    api_v1_prefix: str = API_V1_PREFIX

    @classmethod
    def from_env(cls, environ=None) -> "Settings":
        env = os.environ if environ is None else environ
        raw_origins = env.get("ASTROVA_API_CORS_ORIGINS", "").strip()
        origins = tuple(_split_origins(raw_origins)) if raw_origins else ("*",)
        return cls(
            title=env.get("ASTROVA_API_TITLE", cls.title),
            version=env.get("ASTROVA_API_VERSION", cls.version),
            cors_origins=origins,
            cors_allow_credentials=(
                env.get("ASTROVA_API_CORS_CREDENTIALS", "").strip().lower()
                in {"1", "true", "yes", "on"}
            ),
        )
