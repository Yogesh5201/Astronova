"""
Combustion (Asta) — pure, deterministic.

A graha too close to the Sun is *combust* (asta, "set") — classically held to be
"burnt" by the Sun's proximity and thereby weakened (its significations obscured).
Whether a planet is combust is a purely mechanical test: the angular separation
between the planet and the Sun in ecliptic longitude, compared against a small
per-planet orb. This module encodes ONLY the documented classical orbs and that
separation test. It is integer/degree arithmetic on sidereal longitudes, with NO
Swiss Ephemeris dependency and NO interpretation (fully offline-testable, exactly
like vedic_math / dasha / vargas / aspects / dignities).

SCOPE / VERIFICATION STATUS — read this.
    * Combustion applies to the six grahas Moon..Saturn. The SUN is the reference
      luminary — combustion is measured FROM it, so the Sun cannot itself be
      combust. Rahu/Ketu are shadow points with no physical disc, so combustion
      is not classically defined for them. Passing the Sun or a node raises
      `ValueError`: this module refuses to fabricate a state that has no classical
      meaning (Astrova requirement #30 — never fake).
    * ORBS (degrees from the Sun) are the widely published Brihat Parashara Hora
      Shastra values. Mercury and Venus use a TIGHTER orb when RETROGRADE (vakri)
      — the standard classical refinement (a retrograde inner planet must be
      nearer the Sun to be considered burnt). Sources vary by a degree or two for
      some grahas (notably Mercury 12°–14° and Venus 8°–10°); the standard set is
      used and the source variance is flagged in `conventions()` for expert
      review, never silently resolved.
    * The test is on LONGITUDINAL separation (as the rest of the engine reasons in
      longitude), inclusive at the boundary (separation <= orb ⇒ combust); the
      exact-edge case is measure-zero and the convention is documented.
    * "Cazimi" (a planet within a few arc-minutes of the Sun's exact centre, held
      to be strengthened rather than burnt) is a chiefly Western refinement and is
      deliberately NOT modelled here — flagged out of scope rather than guessed.
    * As everywhere in Astrova: documented algorithm, never LLM-derived; the
      *interpretation* of combustion ("what it means for the person") is NOT this
      module's job.
"""
from __future__ import annotations

from typing import Dict, Tuple

from . import vedic_math as vm

# --------------------------------------------------------------------------- #
# Bodies. The Sun is the reference; the nodes have no disc — both excluded.
# --------------------------------------------------------------------------- #
COMBUSTIBLE: Tuple[str, ...] = ("moon", "mars", "mercury", "jupiter", "venus", "saturn")
REFERENCE: str = "sun"                      # combustion is measured FROM the Sun
NODES: Tuple[str, ...] = ("rahu", "ketu")   # shadow points: combustion undefined

EXCLUSION_REASON: str = (
    "the Sun is the reference luminary (combustion is measured from it, so it "
    "cannot itself be combust); Rahu/Ketu are shadow points with no physical "
    "disc — combustion (asta) applies only to Moon..Saturn"
)

# --------------------------------------------------------------------------- #
# Combustion orbs, in degrees from the Sun, as (direct, retrograde). Mercury and
# Venus tighten when retrograde; the others are unaffected by direction.
# (Brihat Parashara Hora Shastra; the standard published set.)
# --------------------------------------------------------------------------- #
COMBUSTION_ORB: Dict[str, Tuple[float, float]] = {
    "moon":    (12.0, 12.0),
    "mars":    (17.0, 17.0),
    "mercury": (14.0, 12.0),   # (direct, retrograde)
    "jupiter": (11.0, 11.0),
    "venus":   (10.0,  8.0),   # (direct, retrograde)
    "saturn":  (15.0, 15.0),
}

# Planets whose orb depends on retrograde direction (the classical refinement).
_RETRO_SENSITIVE: Tuple[str, ...] = ("mercury", "venus")

# --- integrity anchors: the classical facts, asserted at import -------------- #
assert set(COMBUSTION_ORB) == set(COMBUSTIBLE), "orb table must cover exactly the combustible grahas"
assert REFERENCE == "sun" and REFERENCE not in COMBUSTIBLE, "Sun is the reference, not a combustible body"
assert all(d > 0.0 and r > 0.0 for d, r in COMBUSTION_ORB.values()), "orbs must be positive degrees"
assert all(r <= d for d, r in COMBUSTION_ORB.values()), "retrograde orb is never wider than direct"
# Exactly Mercury & Venus tighten when retrograde; every other body is direction-independent.
for _p, (_d, _r) in COMBUSTION_ORB.items():
    if _p in _RETRO_SENSITIVE:
        assert _r < _d, f"{_p} must tighten when retrograde"
    else:
        assert _r == _d, f"{_p} orb must not depend on direction"
assert COMBUSTION_ORB["mercury"] == (14.0, 12.0) and COMBUSTION_ORB["venus"] == (10.0, 8.0)


# --------------------------------------------------------------------------- #
# Guard
# --------------------------------------------------------------------------- #
def _require_combustible(planet: str) -> str:
    """Normalize + validate a combustible-graha id, else fail LOUD (never guess).

    The Sun and the nodes are rejected on purpose: combustion has no classical
    meaning for them and Astrova will not fabricate one.
    """
    p = planet.lower()
    if p == REFERENCE:
        raise ValueError(
            "'sun': the Sun is the reference luminary — combustion is measured "
            "FROM the Sun, so it cannot itself be combust"
        )
    if p in NODES:
        raise ValueError(
            f"{planet!r}: Rahu/Ketu are shadow points with no physical disc; "
            f"combustion (asta) is not classically defined for them — refusing "
            f"to fabricate."
        )
    if p not in COMBUSTIBLE:
        raise ValueError(
            f"unknown or non-combustible body {planet!r}; expected one of {list(COMBUSTIBLE)}"
        )
    return p


# --------------------------------------------------------------------------- #
# Core math
# --------------------------------------------------------------------------- #
def angular_separation(longitude_a: float, longitude_b: float) -> float:
    """Smallest absolute separation (0..180°) between two ecliptic longitudes.

    Handles wrap-around: separation(359°, 1°) == 2°, not 358°.
    """
    delta = (vm.normalize_longitude(longitude_a) - vm.normalize_longitude(longitude_b)) % 360.0
    return round(min(delta, 360.0 - delta), 6)


def combustion_orb(planet: str, *, retrograde: bool = False) -> float:
    """The combustion orb (degrees from the Sun) for `planet`, honouring the
    Mercury/Venus retrograde tightening."""
    p = _require_combustible(planet)
    direct, retro = COMBUSTION_ORB[p]
    return retro if retrograde else direct


def combustion_state(
    planet: str,
    planet_longitude: float,
    sun_longitude: float,
    *,
    retrograde: bool = False,
) -> Dict[str, object]:
    """Whether `planet` is combust, given its and the Sun's sidereal longitudes.

    Pure: no astronomical data added — only the classical separation test. The
    result records the measured `separation`, the `orb` applied (and whether the
    retrograde orb was used), so the verdict is reproducible and auditable.
    """
    p = _require_combustible(planet)
    separation = angular_separation(planet_longitude, sun_longitude)
    orb = combustion_orb(p, retrograde=retrograde)
    retro_applied = p in _RETRO_SENSITIVE and bool(retrograde)
    return {
        "planet": p,
        "reference": REFERENCE,
        "separation": separation,          # degrees from the Sun (0..180)
        "orb": orb,                        # threshold applied
        "combust": separation <= orb,      # inclusive at the boundary (documented)
        "retrograde": bool(retrograde),
        "retrograde_orb_applied": retro_applied,
    }


# --------------------------------------------------------------------------- #
# Rule-set identity
# --------------------------------------------------------------------------- #
def conventions() -> Dict[str, object]:
    """The combustion rule-set identity — stored with results so they are
    reproducible and their verification status is never lost."""
    return {
        "system": "parashari_combustion_asta",
        "reference": REFERENCE,
        "scope": "six grahas Moon..Saturn; Sun (reference) and Rahu/Ketu (no disc) excluded",
        "measure": "smallest separation in ecliptic LONGITUDE between the graha and the Sun",
        "boundary": "inclusive: separation <= orb ⇒ combust (exact-edge is measure-zero)",
        "orbs_degrees": {p: {"direct": d, "retrograde": r} for p, (d, r) in COMBUSTION_ORB.items()},
        "retrograde_refinement": (
            "Mercury and Venus use a tighter orb when retrograde (vakri): "
            "Mercury 14°→12°, Venus 10°→8°; other grahas are direction-independent"
        ),
        "cazimi": {
            "convention": "out_of_scope",
            "note": "the 'heart of the Sun' (cazimi) strengthening refinement is "
                    "chiefly Western and is deliberately not modelled here",
        },
        "verification": (
            "Orbs are the standard published Brihat Parashara Hora Shastra values. "
            "Sources vary by a degree or two for some grahas (notably Mercury 12°–14° "
            "and Venus 8°–10°, and whether the boundary is strict or inclusive); the "
            "standard set with the Mercury/Venus retrograde tightening is used, and the "
            "variance is flagged for expert confirmation before production trust. The "
            "separation test uses longitude only (not full angular distance incl. "
            "latitude). Interpretation of combustion is out of scope."
        ),
    }
