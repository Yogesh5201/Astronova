"""
The celestial bodies Astrova calculates, and their mapping to Swiss Ephemeris.

Kept swisseph-free by storing the *name* of the Swiss Ephemeris constant
(resolved with getattr in engine.py). This lets the catalog be imported and
tested without the native dependency.

Node convention (documented, Astrova requirement #7):
    Rahu (North Node)  -> Mean Node by default (swe.MEAN_NODE), or True Node
                          (swe.TRUE_NODE) when config.node_type == "true".
    Ketu (South Node)  -> DERIVED as (Rahu + 180) mod 360. Swiss Ephemeris has
                          no dedicated "Ketu" body; deriving it is the standard,
                          unambiguous Vedic convention.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Body:
    id: str                 # stable machine id used in JSON output
    display: str            # English display name (localization happens elsewhere)
    swe_const: str | None   # name of the swe.* constant, or None if derived/node
    is_node: bool = False   # Rahu: resolved to MEAN_NODE/TRUE_NODE per config
    is_derived: bool = False  # Ketu: computed from Rahu, not a direct swe body


# Order is significant: it is the canonical output ordering.
BODIES: tuple[Body, ...] = (
    Body("sun", "Sun", "SUN"),
    Body("moon", "Moon", "MOON"),
    Body("mercury", "Mercury", "MERCURY"),
    Body("venus", "Venus", "VENUS"),
    Body("mars", "Mars", "MARS"),
    Body("jupiter", "Jupiter", "JUPITER"),
    Body("saturn", "Saturn", "SATURN"),
    Body("uranus", "Uranus", "URANUS"),
    Body("neptune", "Neptune", "NEPTUNE"),
    Body("pluto", "Pluto", "PLUTO"),
    Body("rahu", "Rahu", None, is_node=True),
    Body("ketu", "Ketu", None, is_derived=True),
)

BODIES_BY_ID = {b.id: b for b in BODIES}

# The subset the minimal verification (Astrova requirement) must compute.
MINIMAL_VERIFICATION_BODIES = (
    "sun", "moon", "mars", "jupiter", "saturn", "rahu", "ketu",
)
