"""
Ashtakavarga — the bindu (benefic-point) system, pure deterministic arithmetic.

Ashtakavarga ("eight-fold division") scores every sign of the zodiac by how many
benefic points (*bindus*) it collects. For each of the seven classical planets a
**Bhinnashtakavarga** (BAV) is built: eight contributors — the seven planets plus
the Lagna (ascendant) — each donate a bindu to the signs that fall in their own
"benefic places" reckoned from where that contributor sits. Summing the seven
planetary BAVs sign-by-sign gives the **Sarvashtakavarga** (SAV).

This is *pure integer arithmetic on 0-based sign indices* — no astronomy, no
degrees within a sign, and no Swiss Ephemeris dependency (fully offline-testable,
exactly like vedic_math / dasha / vargas / aspects / dignities). It computes the
bindu tallies only; the *interpretation* of a strong or weak sign is not this
module's job.

MECHANIC (counting is INCLUSIVE — a contributor's own sign is the 1st):
    For planet P, for each contributor C sitting in sign s_C, for each benefic
    house h in BENEFIC_PLACES[P][C], place one bindu in sign (s_C + (h - 1)) % 12.
    BAV_P[sign] is the number of bindus that land on that sign (0..8).

VERIFICATION STATUS — read this.
    * The **column totals** each planet's BAV must sum to are a universally cited
      invariant of the classical (Parashari / BPHS) system:
          Sun 48, Moon 49, Mars 39, Mercury 54, Jupiter 56, Venus 52, Saturn 39
      and therefore SAV totals 48+49+39+54+56+52+39 = 337 across the twelve signs.
      These totals are asserted at import, so a mistyped benefic table cannot pass
      silently — the module refuses to load.
    * The **individual benefic-place cells** below are the standard BPHS tables,
      but they are reproduced here from documented sources, and per Astrova's
      integrity rule "single-source recall is not verification." They are FLAGGED
      as pending stage-1 independent cross-check against trusted Jyotish software
      (Parashara's Light / Jagannatha Hora / a published BPHS table) before any
      production trust. The caveat travels with every result via conventions().
      (The totals invariant catches gross errors but not a benefic place that was
      swapped for another within the same planet's table.)
    * SCOPE: this module computes the core BAV and SAV bindu tallies only. The
      *reductions and refinements* — Trikona shodhana, Ekadhipatya shodhana,
      Shodhya Pinda, and the Kakshya (sign-eighth) subdivision — are deliberately
      OUT OF SCOPE here and flagged as future work; they must not be faked.
    * As everywhere in Astrova: documented algorithms, never LLM-derived, and the
      tables are data to be verified, not authority in themselves.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

from . import vedic_math as vm

# --------------------------------------------------------------------------- #
# Subjects and contributors.
#
# CLASSICAL_GRAHAS are the seven planets that each get a Bhinnashtakavarga.
# CONTRIBUTORS are the eight reference points that donate bindus: those seven
# planets plus the Lagna, named "ascendant" to match the rest of the codebase
# (service.divisional_charts / planetary_aspects also key the Lagna as
# "ascendant"). The Lagna is a contributor but is NOT itself the subject of a
# BAV, so it does not appear in the Sarvashtakavarga sum as a separate chart.
# --------------------------------------------------------------------------- #
CLASSICAL_GRAHAS: Tuple[str, ...] = (
    "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn",
)
ASCENDANT = "ascendant"
CONTRIBUTORS: Tuple[str, ...] = CLASSICAL_GRAHAS + (ASCENDANT,)

NUM_SIGNS = 12

# --------------------------------------------------------------------------- #
# Benefic places (bindu tables). BENEFIC_PLACES[planet][contributor] is the
# tuple of 1-based houses (inclusive count from the contributor's own sign) in
# which that contributor grants the planet a bindu. Standard BPHS tables.
#
# FLAGGED: pending stage-1 independent cross-check (see module docstring).
# --------------------------------------------------------------------------- #
BENEFIC_PLACES: Dict[str, Dict[str, Tuple[int, ...]]] = {
    "sun": {
        "sun":       (1, 2, 4, 7, 8, 9, 10, 11),
        "moon":      (3, 6, 10, 11),
        "mars":      (1, 2, 4, 7, 8, 9, 10, 11),
        "mercury":   (3, 5, 6, 9, 10, 11, 12),
        "jupiter":   (5, 6, 9, 11),
        "venus":     (6, 7, 12),
        "saturn":    (1, 2, 4, 7, 8, 9, 10, 11),
        "ascendant": (3, 4, 6, 10, 11, 12),
    },
    "moon": {
        "sun":       (3, 6, 7, 8, 10, 11),
        "moon":      (1, 3, 6, 7, 10, 11),
        "mars":      (2, 3, 5, 6, 9, 10, 11),
        "mercury":   (1, 3, 4, 5, 7, 8, 10, 11),
        "jupiter":   (1, 4, 7, 8, 10, 11, 12),
        "venus":     (3, 4, 5, 7, 9, 10, 11),
        "saturn":    (3, 5, 6, 11),
        "ascendant": (3, 6, 10, 11),
    },
    "mars": {
        "sun":       (3, 5, 6, 10, 11),
        "moon":      (3, 6, 11),
        "mars":      (1, 2, 4, 7, 8, 10, 11),
        "mercury":   (3, 5, 6, 11),
        "jupiter":   (6, 10, 11, 12),
        "venus":     (6, 8, 11, 12),
        "saturn":    (1, 4, 7, 8, 9, 10, 11),
        "ascendant": (1, 3, 6, 10, 11),
    },
    "mercury": {
        "sun":       (5, 6, 9, 11, 12),
        "moon":      (2, 4, 6, 8, 10, 11),
        "mars":      (1, 2, 4, 7, 8, 9, 10, 11),
        "mercury":   (1, 3, 5, 6, 9, 10, 11, 12),
        "jupiter":   (6, 8, 11, 12),
        "venus":     (1, 2, 3, 4, 5, 8, 9, 11),
        "saturn":    (1, 2, 4, 7, 8, 9, 10, 11),
        "ascendant": (1, 2, 4, 6, 8, 10, 11),
    },
    "jupiter": {
        "sun":       (1, 2, 3, 4, 7, 8, 9, 10, 11),
        "moon":      (2, 5, 7, 9, 11),
        "mars":      (1, 2, 4, 7, 8, 10, 11),
        "mercury":   (1, 2, 4, 5, 6, 9, 10, 11),
        "jupiter":   (1, 2, 3, 4, 7, 8, 10, 11),
        "venus":     (2, 5, 6, 9, 10, 11),
        "saturn":    (3, 5, 6, 12),
        "ascendant": (1, 2, 4, 5, 6, 7, 9, 10, 11),
    },
    "venus": {
        "sun":       (8, 11, 12),
        "moon":      (1, 2, 3, 4, 5, 8, 9, 11, 12),
        "mars":      (3, 5, 6, 9, 11, 12),
        "mercury":   (3, 5, 6, 9, 11),
        "jupiter":   (5, 8, 9, 10, 11),
        "venus":     (1, 2, 3, 4, 5, 8, 9, 10, 11),
        "saturn":    (3, 4, 5, 8, 9, 10, 11),
        "ascendant": (1, 2, 3, 4, 5, 8, 9, 11),
    },
    "saturn": {
        "sun":       (1, 2, 4, 7, 8, 10, 11),
        "moon":      (3, 6, 11),
        "mars":      (3, 5, 6, 10, 11, 12),
        "mercury":   (6, 8, 9, 10, 11, 12),
        "jupiter":   (5, 6, 11, 12),
        "venus":     (6, 11, 12),
        "saturn":    (3, 5, 6, 11),
        "ascendant": (1, 3, 4, 6, 10, 11),
    },
}

# The classical published per-planet BAV totals (a universally cited invariant).
EXPECTED_BAV_TOTALS: Dict[str, int] = {
    "sun": 48, "moon": 49, "mars": 39, "mercury": 54,
    "jupiter": 56, "venus": 52, "saturn": 39,
}
SAV_TOTAL = 337

# --------------------------------------------------------------------------- #
# Integrity anchors — asserted at import so an accidental edit to a benefic
# table can never silently change the invariants of the system.
# --------------------------------------------------------------------------- #
# 1. Every classical planet has a table keyed by exactly the eight contributors.
assert tuple(BENEFIC_PLACES) == CLASSICAL_GRAHAS
for _p, _rows in BENEFIC_PLACES.items():
    assert tuple(_rows) == CONTRIBUTORS, f"{_p}: contributor rows must be {CONTRIBUTORS}"
    for _c, _houses in _rows.items():
        # 2. Houses are 1..12 and listed once (a benefic place is in or out).
        assert all(1 <= h <= NUM_SIGNS for h in _houses), f"{_p}/{_c}: house out of 1..12"
        assert len(set(_houses)) == len(_houses), f"{_p}/{_c}: duplicate benefic house"
        assert list(_houses) == sorted(_houses), f"{_p}/{_c}: houses must be sorted"

# 3. Each planet's benefic places sum to its classical BAV total (48/49/39/...).
BAV_TOTALS: Dict[str, int] = {
    p: sum(len(h) for h in rows.values()) for p, rows in BENEFIC_PLACES.items()
}
assert BAV_TOTALS == EXPECTED_BAV_TOTALS, f"BAV totals {BAV_TOTALS} != {EXPECTED_BAV_TOTALS}"
# 4. The seven totals sum to the canonical Sarvashtakavarga grand total, 337.
assert sum(BAV_TOTALS.values()) == SAV_TOTAL


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #
def _require_all_contributors(sign_by_contributor: Dict[str, int]) -> Dict[str, int]:
    """Return {contributor: 0-based sign} for the eight contributors, or raise.

    Ashtakavarga is undefined without all eight reference points (the seven
    classical planets + the Lagna). Rather than fabricate a missing position,
    this raises ValueError naming what is absent — consistent with Astrova's
    "hard-fail, never invent" rule."""
    missing = [c for c in CONTRIBUTORS if c not in sign_by_contributor]
    if missing:
        raise ValueError(
            "Ashtakavarga requires all eight contributors "
            f"{CONTRIBUTORS}; missing: {missing}. Refusing to fabricate positions."
        )
    return {c: int(sign_by_contributor[c]) % NUM_SIGNS for c in CONTRIBUTORS}


def _require_classical(planet: str) -> str:
    p = planet.lower()
    if p not in BENEFIC_PLACES:
        raise ValueError(
            f"{planet!r} has no Bhinnashtakavarga; expected one of {CLASSICAL_GRAHAS}"
        )
    return p


# --------------------------------------------------------------------------- #
# Core computations
# --------------------------------------------------------------------------- #
def benefic_places(planet: str, contributor: str) -> Tuple[int, ...]:
    """The 1-based benefic houses `contributor` grants `planet` (inclusive count)."""
    p = _require_classical(planet)
    c = contributor.lower()
    if c not in CONTRIBUTORS:
        raise ValueError(f"{contributor!r} is not a contributor; expected {CONTRIBUTORS}")
    return BENEFIC_PLACES[p][c]


def bhinnashtakavarga(planet: str, sign_by_contributor: Dict[str, int]) -> Tuple[int, ...]:
    """The Bhinnashtakavarga (BAV) of `planet`: a 12-tuple of bindus per sign.

    Index 0 is Aries .. index 11 is Pisces (0-based sign indices, matching
    vedic_math.sign_index). Each value is 0..8. Requires all eight contributor
    positions; raises ValueError if any is missing (never fabricates).
    """
    p = _require_classical(planet)
    signs = _require_all_contributors(sign_by_contributor)
    tally = [0] * NUM_SIGNS
    for contributor, houses in BENEFIC_PLACES[p].items():
        base = signs[contributor]
        for h in houses:
            tally[(base + h - 1) % NUM_SIGNS] += 1
    return tuple(tally)


def all_bhinna(sign_by_contributor: Dict[str, int]) -> Dict[str, Tuple[int, ...]]:
    """The Bhinnashtakavarga of every classical planet, keyed by planet id."""
    signs = _require_all_contributors(sign_by_contributor)
    return {p: bhinnashtakavarga(p, signs) for p in CLASSICAL_GRAHAS}


def sarvashtakavarga(sign_by_contributor: Dict[str, int]) -> Tuple[int, ...]:
    """The Sarvashtakavarga (SAV): sign-by-sign sum of the seven planetary BAVs.

    Returns a 12-tuple (Aries..Pisces) whose values sum to 337.
    """
    signs = _require_all_contributors(sign_by_contributor)
    total = [0] * NUM_SIGNS
    for p in CLASSICAL_GRAHAS:
        for i, v in enumerate(bhinnashtakavarga(p, signs)):
            total[i] += v
    return tuple(total)


def bindus_in_sign(planet: str, sign_index: int, sign_by_contributor: Dict[str, int]) -> int:
    """Bindus `planet` has in a specific 0-based `sign_index` (0..8)."""
    return bhinnashtakavarga(planet, sign_by_contributor)[sign_index % NUM_SIGNS]


def sav_in_sign(sign_index: int, sign_by_contributor: Dict[str, int]) -> int:
    """Sarvashtakavarga bindus in a specific 0-based `sign_index` (0..56 possible)."""
    return sarvashtakavarga(sign_by_contributor)[sign_index % NUM_SIGNS]


def conventions() -> Dict[str, object]:
    """The Ashtakavarga rule-set identity — stored with results so they are
    reproducible and their verification status is never lost."""
    return {
        "system": "parashari_ashtakavarga",
        "counting": "whole-sign, inclusive (a contributor's own sign is the 1st; "
                    "benefic house h lands in sign (contributor_sign + h - 1) mod 12)",
        "subjects": list(CLASSICAL_GRAHAS),
        "contributors": list(CONTRIBUTORS),
        "sign_index": "0-based, Aries=0 .. Pisces=11 (matches vedic_math.sign_index)",
        "bav_range": "each sign holds 0..8 bindus in a Bhinnashtakavarga",
        "bav_totals": dict(BAV_TOTALS),
        "sav_total": SAV_TOTAL,
        "scope": "core Bhinnashtakavarga (BAV) and Sarvashtakavarga (SAV) bindu "
                 "tallies only — Trikona/Ekadhipatya shodhana, Shodhya Pinda and "
                 "Kakshya subdivision are out of scope and must not be faked",
        "verification": "The per-planet column totals (48/49/39/54/56/52/39 = 337) "
                        "are a universally cited invariant and are asserted at "
                        "import. The individual benefic-place cells are the standard "
                        "BPHS tables reproduced from documented sources and remain "
                        "PENDING stage-1 independent cross-check against trusted "
                        "Jyotish software before production trust. Interpretation is "
                        "out of scope.",
    }
