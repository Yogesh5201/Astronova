"""
Gochara (transits) — pure, deterministic whole-sign transit geometry & results.

Gochara judges how a *currently transiting* planet affects a native by the house
it occupies counted from a reference sign — classically the natal **Moon**
(Chandra Lagna), sometimes the Lagna. This module computes:

    1. The transit HOUSE of a body from any reference sign (whole-sign,
       inclusive count — undisputed mechanic, pure integer arithmetic).
    2. The classical "favorable houses from the Moon" verdict per planet.
    3. The Vedha (obstruction) that can cancel a transit result.
    4. Ashtakavarga transit strength — the bindus the transited sign holds in the
       planet's own Bhinnashtakavarga (reuses the verified ashtakavarga engine).

Like vedic_math / dasha / vargas / aspects / dignities / ashtakavarga this is
fully offline (no Swiss Ephemeris). It reports transit *positions and classical
verdicts* only — never interpretation ("what this period feels like").

VERIFICATION STATUS — read this.
    * The transit-HOUSE mechanic (inclusive whole-sign counting from a reference
      sign) is undisputed and asserted at import.
    * The **favorable-houses-from-Moon** table (GOCHARA_BENEFIC_HOUSES) is the
      standard classical table (Brihat Samhita / standard Gochara texts). It is
      reproduced here from documented sources, so per Astrova's rule "single-
      source recall is not verification" it is FLAGGED pending stage-1 independent
      cross-check against trusted Jyotish software before production trust.
    * **Vedha (obstruction) is the most variable piece across sources.** The
      VEDHA_HOUSES table and its exceptions (no Vedha between Sun–Saturn or
      Moon–Mercury) are the commonly published values, but they are opt-in
      (use_vedha) and flagged for expert review. The table is structurally locked
      to GOCHARA_BENEFIC_HOUSES at import so the two can never silently drift.
    * Rahu/Ketu gochara is DISPUTED: several sources give the nodes no gochara
      table at all. We therefore compute the nodes' transit HOUSE (pure) but do
      NOT emit a favorable/unfavorable verdict for them — consistent with the
      dignities engine refusing to fabricate nodal data.
    * The Ashtakavarga transit-strength threshold (bindus in the transited sign)
      and the Kakshya sub-division are convention-dependent; the raw bindu count
      is exact, the >threshold classification is flagged, and Kakshya is out of
      scope. As everywhere: documented algorithms, never LLM-derived.
"""
from __future__ import annotations

from typing import Dict, FrozenSet, List, Tuple

from . import vedic_math as vm

# --------------------------------------------------------------------------- #
# Subjects. The seven classical grahas have a gochara verdict table. The nodes
# transit (their house is computable) but their gochara table is disputed, so
# they get no favorable/unfavorable verdict here.
# --------------------------------------------------------------------------- #
GOCHARA_GRAHAS: Tuple[str, ...] = (
    "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn",
)
NODES: Tuple[str, ...] = ("rahu", "ketu")

NUM_SIGNS = 12

# Favorable transit houses counted from the Moon (inclusive; the Moon's own sign
# is the 1st). Standard classical table — FLAGGED pending stage-1 cross-check.
GOCHARA_BENEFIC_HOUSES: Dict[str, Tuple[int, ...]] = {
    "sun":     (3, 6, 10, 11),
    "moon":    (1, 3, 6, 7, 10, 11),
    "mars":    (3, 6, 11),
    "mercury": (2, 4, 6, 8, 10, 11),
    "jupiter": (2, 5, 7, 9, 11),
    "venus":   (1, 2, 3, 4, 5, 8, 9, 11, 12),
    "saturn":  (3, 6, 11),
}

# Vedha (obstruction) house for each favorable house: if another (non-excepted)
# planet occupies the paired house, the result is obstructed. Commonly published
# table — the MOST variable piece; opt-in and FLAGGED for expert review.
VEDHA_HOUSES: Dict[str, Dict[int, int]] = {
    "sun":     {3: 9, 6: 12, 10: 4, 11: 5},
    "moon":    {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8},
    "mars":    {3: 12, 6: 9, 11: 5},
    "mercury": {2: 5, 4: 3, 6: 9, 8: 1, 10: 7, 11: 12},
    "jupiter": {2: 12, 5: 4, 7: 3, 9: 10, 11: 8},
    "venus":   {1: 8, 2: 7, 3: 1, 4: 10, 5: 9, 8: 5, 9: 11, 11: 3, 12: 6},
    "saturn":  {3: 12, 6: 9, 11: 5},
}

# Classical exceptions: no Vedha operates between these pairs.
VEDHA_EXCEPTION_PAIRS: FrozenSet[FrozenSet[str]] = frozenset({
    frozenset({"sun", "saturn"}),
    frozenset({"moon", "mercury"}),
})

# Ashtakavarga transit strength: a transited sign holding MORE than this many
# bindus (in the planet's own BAV) is treated as strong, fewer as weak, equal as
# neutral. Threshold convention varies across sources → FLAGGED.
AV_TRANSIT_THRESHOLD = 4

# --- integrity anchors: undisputed structure asserted at import -------------- #
assert tuple(GOCHARA_BENEFIC_HOUSES) == GOCHARA_GRAHAS
for _p, _houses in GOCHARA_BENEFIC_HOUSES.items():
    assert all(1 <= h <= NUM_SIGNS for h in _houses), f"{_p}: gochara house out of 1..12"
    assert len(set(_houses)) == len(_houses), f"{_p}: duplicate gochara house"
    assert list(_houses) == sorted(_houses), f"{_p}: gochara houses must be sorted"
# Vedha table is structurally locked to the favorable-houses table so they can
# never drift apart, and every vedha target is a valid, distinct house.
assert tuple(VEDHA_HOUSES) == GOCHARA_GRAHAS
for _p, _vmap in VEDHA_HOUSES.items():
    assert tuple(sorted(_vmap)) == GOCHARA_BENEFIC_HOUSES[_p], \
        f"{_p}: vedha keys must equal its favorable houses"
    for _fav, _ved in _vmap.items():
        assert 1 <= _ved <= NUM_SIGNS, f"{_p}/{_fav}: vedha house out of 1..12"
        assert _ved != _fav, f"{_p}/{_fav}: a house cannot obstruct itself"


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #
def _require_gochara_graha(planet: str) -> str:
    p = planet.lower()
    if p in NODES:
        raise ValueError(
            f"{planet!r} gochara is disputed (nodes have no agreed gochara table); "
            "its transit house is computable but no favorable/unfavorable verdict "
            "is emitted. Refusing to fabricate one."
        )
    if p not in GOCHARA_BENEFIC_HOUSES:
        raise ValueError(
            f"{planet!r} has no gochara table; expected one of {GOCHARA_GRAHAS}"
        )
    return p


# --------------------------------------------------------------------------- #
# Core transit geometry (undisputed, pure)
# --------------------------------------------------------------------------- #
def transit_house(reference_sign: int, transit_sign: int) -> int:
    """The whole-sign house (1..12) of `transit_sign` counted inclusively from
    `reference_sign` (the reference's own sign is the 1st). Both are 0-based
    sign indices; works for any body, disputed or not."""
    return ((int(transit_sign) - int(reference_sign)) % NUM_SIGNS) + 1


def transit_house_from_longitudes(reference_longitude: float, transit_longitude: float) -> int:
    """Convenience: transit_house from two sidereal longitudes (degree within the
    sign is irrelevant to whole-sign gochara)."""
    return transit_house(vm.sign_index(reference_longitude), vm.sign_index(transit_longitude))


# --------------------------------------------------------------------------- #
# Classical favorable-house verdict (flagged; classical grahas only)
# --------------------------------------------------------------------------- #
def favorable_houses(planet: str) -> Tuple[int, ...]:
    """The classical favorable transit houses (from the Moon) for `planet`."""
    return GOCHARA_BENEFIC_HOUSES[_require_gochara_graha(planet)]


def is_favorable_house(planet: str, house: int) -> bool:
    """Is `house` (1..12, from the Moon) a favorable transit house for `planet`?"""
    return ((house - 1) % NUM_SIGNS) + 1 in favorable_houses(planet)


def gochara_result(planet: str, moon_sign: int, transit_sign: int) -> Dict[str, object]:
    """Classical gochara verdict for one classical graha transiting `transit_sign`,
    judged from the natal `moon_sign` (both 0-based sign indices).

    Returns {planet, moon_sign, transit_sign, house_from_moon, favorable}. The
    favorable/unfavorable call is the standard-table verdict and does NOT yet
    apply Vedha (use `vedha_obstructed` / the service layer for that). Raises for
    nodes/unknown bodies rather than fabricating a verdict."""
    p = _require_gochara_graha(planet)
    house = transit_house(moon_sign, transit_sign)
    return {
        "planet": p,
        "moon_sign": int(moon_sign) % NUM_SIGNS,
        "transit_sign": int(transit_sign) % NUM_SIGNS,
        "house_from_moon": house,
        "favorable": house in GOCHARA_BENEFIC_HOUSES[p],
    }


# --------------------------------------------------------------------------- #
# Vedha (obstruction) — most disputed; opt-in and flagged
# --------------------------------------------------------------------------- #
def vedha_house_for(planet: str, house: int) -> "int | None":
    """The obstructing (vedha) house for `planet`'s transit `house` from the Moon,
    or None if that house has no listed vedha (e.g. a non-favorable house)."""
    p = _require_gochara_graha(planet)
    return VEDHA_HOUSES[p].get(((house - 1) % NUM_SIGNS) + 1)


def _vedha_excepted(planet: str, other: str) -> bool:
    return frozenset({planet.lower(), other.lower()}) in VEDHA_EXCEPTION_PAIRS


def vedha_obstructed(planet: str, moon_sign: int, sign_by_body: Dict[str, int]) -> Dict[str, object]:
    """Whether `planet`'s current transit result is obstructed by Vedha.

    `sign_by_body` maps transiting body ids -> 0-based sign indices (the same
    transit positions used elsewhere), and must include `planet`. A result is
    obstructed if the planet's transit house has a vedha house and some OTHER
    body (not an excepted counterpart) occupies the sign in that vedha house
    (reckoned from the Moon). Returns {planet, house_from_moon, vedha_house,
    obstructed, obstructing_bodies}. Vedha is FLAGGED for expert review."""
    p = _require_gochara_graha(planet)
    if p not in sign_by_body:
        raise ValueError(f"sign_by_body must include the transiting planet {p!r}")
    house = transit_house(moon_sign, sign_by_body[p])
    vhouse = VEDHA_HOUSES[p].get(house)
    if vhouse is None:
        return {"planet": p, "house_from_moon": house, "vedha_house": None,
                "obstructed": False, "obstructing_bodies": []}
    vedha_sign = (int(moon_sign) + (vhouse - 1)) % NUM_SIGNS
    obstructing = sorted(
        b for b, s in sign_by_body.items()
        if b != p and int(s) % NUM_SIGNS == vedha_sign and not _vedha_excepted(p, b)
    )
    return {
        "planet": p,
        "house_from_moon": house,
        "vedha_house": vhouse,
        "obstructed": bool(obstructing),
        "obstructing_bodies": obstructing,
    }


# --------------------------------------------------------------------------- #
# Ashtakavarga transit strength (reuses the verified BAV engine's output)
# --------------------------------------------------------------------------- #
def transit_ashtakavarga_bindus(bav_bindus, transit_sign: int) -> int:
    """Bindus the transited sign holds in a planet's own Bhinnashtakavarga.

    `bav_bindus` is the planet's 12-length BAV array (index 0 = Aries), exactly
    as produced by ashtakavarga.bhinnashtakavarga(). Higher is stronger."""
    if len(bav_bindus) != NUM_SIGNS:
        raise ValueError(f"bav_bindus must have {NUM_SIGNS} entries, got {len(bav_bindus)}")
    return int(bav_bindus[int(transit_sign) % NUM_SIGNS])


def ashtakavarga_transit_strength(bav_bindus, transit_sign: int,
                                  *, threshold: int = AV_TRANSIT_THRESHOLD) -> Dict[str, object]:
    """Ashtakavarga transit strength for a planet transiting `transit_sign`.

    Returns {transit_sign, bindus, threshold, classification} where classification
    is "strong" (bindus > threshold), "weak" (< threshold) or "neutral" (==).
    The bindu count is exact; the threshold classification is convention-
    dependent and FLAGGED (see conventions())."""
    bindus = transit_ashtakavarga_bindus(bav_bindus, transit_sign)
    if bindus > threshold:
        cls = "strong"
    elif bindus < threshold:
        cls = "weak"
    else:
        cls = "neutral"
    return {
        "transit_sign": int(transit_sign) % NUM_SIGNS,
        "bindus": bindus,
        "threshold": threshold,
        "classification": cls,
    }


def conventions() -> Dict[str, object]:
    """The gochara rule-set identity — stored with results so they are
    reproducible and their verification status is never lost."""
    return {
        "system": "parashari_gochara",
        "reference": "houses counted inclusively from the natal Moon (Chandra "
                     "Lagna) by default; the Lagna may be used as an alternative "
                     "reference — pass its sign instead",
        "counting": "whole-sign, inclusive (the reference's own sign is the 1st)",
        "subjects": list(GOCHARA_GRAHAS),
        "sign_index": "0-based, Aries=0 .. Pisces=11 (matches vedic_math.sign_index)",
        "favorable_houses_from_moon": {p: list(h) for p, h in GOCHARA_BENEFIC_HOUSES.items()},
        "vedha": {
            "table": {p: dict(v) for p, v in VEDHA_HOUSES.items()},
            "exceptions": ["sun<->saturn (no vedha)", "moon<->mercury (no vedha)"],
            "note": "Vedha (obstruction) is opt-in and the most variable piece "
                    "across sources; flagged for expert review.",
        },
        "ashtakavarga_transit": {
            "rule": "judge a transit by the bindus the transited sign holds in the "
                    "planet's own Bhinnashtakavarga (from the natal chart)",
            "threshold": AV_TRANSIT_THRESHOLD,
            "note": "raw bindu count is exact; the >threshold classification is "
                    "convention-dependent; Kakshya sub-division is out of scope",
        },
        "nodes": "Rahu/Ketu gochara is disputed — their transit HOUSE is computed "
                 "but no favorable/unfavorable verdict is emitted (never fabricated)",
        "scope": "transit house, classical favorable-house verdict, Vedha, and "
                 "Ashtakavarga transit strength — no interpretation",
        "verification": "The transit-house mechanic is undisputed and asserted at "
                        "import. The favorable-houses-from-Moon and Vedha tables are "
                        "standard classical tables reproduced from documented "
                        "sources and remain PENDING stage-1 independent cross-check "
                        "against trusted Jyotish software before production trust. "
                        "Interpretation is out of scope.",
    }
