"""
Yogas & Doshas — classical Vedic *pattern* detection (PURE, offline, no swisseph).

This engine detects whether a chart exhibits certain named classical
combinations (yogas) and afflictions (doshas). It reports the STRUCTURAL,
geometric FACT of a pattern's presence — it does NOT interpret what a pattern
means for a person's life. Interpretation belongs to the reviewed rule engine
and the AI layer (Phase 4).

INTEGRITY POSTURE (same discipline as every Astrova derived layer)
------------------------------------------------------------------
* The *skeleton* of each detector below is classical (BPHS / widely published),
  but Jyotish practice carries GENUINE inter-source disagreement about several
  definitions. We therefore split the surface into three honest tiers:

  1. UNDISPUTED, asserted at import — the kendra houses (1/4/7/10), the
     Pancha-Mahapurusha planet→yoga map, sign lordship (derived from
     `vedic_math.RASHIS`, the single source of truth so it can never drift).
  2. CONVENTION-FLAGGED, computed but flagged — the Mangal-dosha house set and
     reference body, node inclusion in the Moon-based yogas, Kaal-Sarp validity,
     Budha-Aditya combustion, and the Adhi-yoga strictness threshold. These are
     reproduced from documented sources and remain PENDING stage-1 independent
     cross-check against trusted Jyotish software before production trust.
  3. DEFERRED, deliberately NOT faked — Raja/Dhana yogas (need a full
     house-lordship-chain classification whose membership varies by source),
     Neecha-Bhanga Raja Yoga (many competing cancellation rules), and Sade Sati
     (a TRANSIT phenomenon that belongs to the gochara layer, not the natal
     chart). These are listed in `conventions()['deferred']` with reasons and
     are never invented.

* Rahu/Ketu carry no sign lordship, so they are excluded from lordship-based
  detectors (parivartana); they ARE used as the axis for Kaal Sarp and may be
  optionally counted in the Moon-based yogas (flagged, default off).

Nothing here is self-certified and nothing is LLM-derived; every asserted datum
is an undisputed classical constant or is derived from an already-verified
table.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from . import vedic_math as vm
from . import dignities as dg

# --- Undisputed structural constants ----------------------------------------

KENDRA_HOUSES: Tuple[int, ...] = (1, 4, 7, 10)          # angular
PANAPHARA_HOUSES: Tuple[int, ...] = (2, 5, 8, 11)       # succedent
APOKLIMA_HOUSES: Tuple[int, ...] = (3, 6, 9, 12)        # cadent
TRIKONA_HOUSES: Tuple[int, ...] = (1, 5, 9)             # trine

CLASSICAL_GRAHAS: Tuple[str, ...] = dg.CLASSICAL_GRAHAS  # sun..saturn (7)
NODES: Tuple[str, ...] = dg.NODES                        # rahu, ketu

# The five Pancha-Mahapurusha ("great person") yogas. Sun & Moon are luminaries
# and are NOT part of this scheme — only the five non-luminary grahas qualify.
MAHAPURUSHA_NAMES: Dict[str, str] = {
    "mars": "Ruchaka",
    "mercury": "Bhadra",
    "jupiter": "Hamsa",
    "venus": "Malavya",
    "saturn": "Sasa",
}

# Natural benefics used by the Adhi yoga (the Moon is the reference point).
# Mercury's benefic status is classically conditional on association; we treat
# it as a benefic here and FLAG that in conventions().
ADHI_BENEFICS: Tuple[str, ...] = ("jupiter", "venus", "mercury")

# Grahas considered "planets" for the Moon-based Sunapha/Anapha/Durudhara/
# Kemadruma yogas: the five non-luminary star-planets. The Sun is always
# excluded (luminary); the nodes are excluded BY DEFAULT (flagged, optional).
MOON_YOGA_PLANETS: Tuple[str, ...] = ("mars", "mercury", "jupiter", "venus", "saturn")

# Mangal ("Manglik" / Kuja) dosha — GENUINELY disputed house set. The widely
# cited north-Indian set includes the 2nd; a common variant drops it. We expose
# both and default to the inclusive set, flagged.
MANGAL_HOUSES_WITH_SECOND: Tuple[int, ...] = (1, 2, 4, 7, 8, 12)
MANGAL_HOUSES_WITHOUT_SECOND: Tuple[int, ...] = (1, 4, 7, 8, 12)
MANGAL_REFERENCES: Tuple[str, ...] = ("lagna", "moon", "venus")

# ---------------------------------------------------------------------------
# Import-time asserts: lock the undisputed facts so a typo can't ship silently.
# ---------------------------------------------------------------------------
assert KENDRA_HOUSES == (1, 4, 7, 10)
assert set(KENDRA_HOUSES) | set(PANAPHARA_HOUSES) | set(APOKLIMA_HOUSES) == set(range(1, 13))
assert set(TRIKONA_HOUSES) <= set(range(1, 13))
# Mahapurusha is exactly the five non-luminary classical grahas.
assert set(MAHAPURUSHA_NAMES) == {"mars", "mercury", "jupiter", "venus", "saturn"}
assert "sun" not in MAHAPURUSHA_NAMES and "moon" not in MAHAPURUSHA_NAMES
# Every Mahapurusha planet must have both an own-sign set and an exaltation sign.
for _p in MAHAPURUSHA_NAMES:
    assert _p in dg.OWN_SIGNS and dg.OWN_SIGNS[_p], _p
    assert _p in dg.EXALTATION, _p
# Adhi benefics are a subset of the classical grahas.
assert set(ADHI_BENEFICS) <= set(CLASSICAL_GRAHAS)
# The two Mangal house sets differ only by the 2nd house.
assert set(MANGAL_HOUSES_WITH_SECOND) - set(MANGAL_HOUSES_WITHOUT_SECOND) == {2}


# ---------------------------------------------------------------------------
# Pure structural helpers
# ---------------------------------------------------------------------------
def sign_lord(sign_index: int) -> str:
    """Ruler of a 0-based sign index, straight from `vedic_math.RASHIS`."""
    return vm.RASHIS[sign_index % 12][3]


# The lordship map cannot drift from the single source of truth.
assert [sign_lord(i) for i in range(12)] == [r[3] for r in vm.RASHIS]


def house_from(reference_sign: int, target_sign: int) -> int:
    """Inclusive whole-sign house of `target_sign` counted from `reference_sign`
    (reference itself = 1st house). Both are 0-based sign indices; result 1..12."""
    return ((int(target_sign) - int(reference_sign)) % 12) + 1


def is_kendra(house: int) -> bool:
    return house in KENDRA_HOUSES


def _sign_of(longitude: float) -> int:
    return vm.sign_index(longitude)


# ---------------------------------------------------------------------------
# Pancha Mahapurusha yogas
# ---------------------------------------------------------------------------
def mahapurusha_yoga(planet: str, sign_index: int, house_from_lagna: int) -> Optional[Dict[str, object]]:
    """Return the Mahapurusha finding for `planet` if it is (a) in its OWN or
    EXALTATION sign AND (b) in a kendra from the Lagna; else None.

    `planet` must be one of the five non-luminary grahas; passing the Sun, Moon,
    a node or an unknown body raises (we never invent a scheme that doesn't
    exist classically)."""
    planet = planet.lower()
    if planet not in MAHAPURUSHA_NAMES:
        raise ValueError(
            f"{planet!r} has no Pancha-Mahapurusha yoga; expected one of "
            f"{sorted(MAHAPURUSHA_NAMES)}")
    si = int(sign_index) % 12
    in_own = si in dg.OWN_SIGNS[planet]
    in_exalt = si == dg.EXALTATION[planet][0]
    if not (in_own or in_exalt) or not is_kendra(house_from_lagna):
        return None
    return {
        "yoga": MAHAPURUSHA_NAMES[planet],
        "planet": planet,
        "dignity": "exalted" if in_exalt else "own_sign",
        "house_from_lagna": house_from_lagna,
    }


# ---------------------------------------------------------------------------
# Two-body conjunction / kendra yogas
# ---------------------------------------------------------------------------
def gaja_kesari(moon_sign: int, jupiter_sign: int) -> Dict[str, object]:
    """Gaja-Kesari: Jupiter in a kendra (1/4/7/10) from the Moon."""
    h = house_from(moon_sign, jupiter_sign)
    return {"present": is_kendra(h), "jupiter_house_from_moon": h}


def budha_aditya(sun_sign: int, mercury_sign: int) -> Dict[str, object]:
    """Budha-Aditya: Sun and Mercury conjunct (same sign). Combustion is a
    frequent caveat (Mercury near the Sun is often combust) — flagged."""
    return {"present": int(sun_sign) % 12 == int(mercury_sign) % 12}


def chandra_mangala(moon_sign: int, mars_sign: int) -> Dict[str, object]:
    """Chandra-Mangala: Moon and Mars conjunct (same sign). Mutual-aspect
    variants exist and are flagged, not detected here."""
    return {"present": int(moon_sign) % 12 == int(mars_sign) % 12}


# ---------------------------------------------------------------------------
# Moon-based yogas: Sunapha / Anapha / Durudhara / Kemadruma
# ---------------------------------------------------------------------------
def moon_associations(
    moon_sign: int,
    planet_signs: Dict[str, int],
    *,
    include_nodes: bool = False,
) -> Dict[str, object]:
    """Classify the Moon's neighbourhood from the star-planets (Sun always
    excluded; nodes excluded by default, flagged).

    * Sunapha   — a planet in the 2nd from the Moon.
    * Anapha    — a planet in the 12th from the Moon.
    * Durudhara — both the 2nd and 12th are occupied.
    * Kemadruma — the 2nd, 12th AND the Moon's own sign are all empty (the Moon
                  is isolated). Additional kendra/aspect cancellations exist and
                  are flagged, not applied.
    """
    considered = list(MOON_YOGA_PLANETS)
    if include_nodes:
        considered = considered + list(NODES)
    ms = int(moon_sign) % 12
    in_2nd, in_12th, with_moon = [], [], []
    for body in considered:
        if body not in planet_signs:
            continue
        h = house_from(ms, planet_signs[body])
        if h == 2:
            in_2nd.append(body)
        elif h == 12:
            in_12th.append(body)
        elif h == 1:
            with_moon.append(body)
    sunapha = bool(in_2nd)
    anapha = bool(in_12th)
    durudhara = sunapha and anapha
    kemadruma = not sunapha and not anapha and not with_moon
    return {
        "sunapha": {"present": sunapha, "planets": in_2nd},
        "anapha": {"present": anapha, "planets": in_12th},
        "durudhara": {"present": durudhara},
        "kemadruma": {"present": kemadruma, "conjunct_moon": with_moon},
        "include_nodes": include_nodes,
    }


def adhi_yoga(moon_sign: int, benefic_signs: Dict[str, int]) -> Dict[str, object]:
    """Adhi yoga: natural benefics (Jupiter/Venus/Mercury) in the 6th, 7th and
    8th from the Moon. Sources differ on strictness — some require all three
    houses tenanted, others any benefic in the arc. We report both readings."""
    ms = int(moon_sign) % 12
    occupied: Dict[int, List[str]] = {6: [], 7: [], 8: []}
    for body in ADHI_BENEFICS:
        if body not in benefic_signs:
            continue
        h = house_from(ms, benefic_signs[body])
        if h in occupied:
            occupied[h].append(body)
    houses_occupied = {h for h, bs in occupied.items() if bs}
    return {
        "present_lenient": bool(houses_occupied),          # any benefic in 6/7/8
        "present_strict": houses_occupied == {6, 7, 8},    # all three tenanted
        "houses_occupied": sorted(houses_occupied),
        "benefics": {h: occupied[h] for h in (6, 7, 8) if occupied[h]},
    }


# ---------------------------------------------------------------------------
# Parivartana (mutual sign exchange)
# ---------------------------------------------------------------------------
def parivartana_pairs(planet_signs: Dict[str, int]) -> List[Dict[str, object]]:
    """All unordered pairs (A, B) where A sits in a sign lorded by B and B sits
    in a sign lorded by A (mutual reception). Nodes have no lordship and are
    skipped. The three classical *types* (Maha/Khala/Dainya, by house) are a
    further classification and are out of scope here."""
    bodies = [b for b in planet_signs if b in CLASSICAL_GRAHAS]
    pairs: List[Dict[str, object]] = []
    for i in range(len(bodies)):
        for j in range(i + 1, len(bodies)):
            a, b = bodies[i], bodies[j]
            if sign_lord(planet_signs[a]) == b and sign_lord(planet_signs[b]) == a:
                pair = sorted([a, b])
                pairs.append({
                    "planets": pair,
                    "signs": {pair[0]: (int(planet_signs[pair[0]]) % 12) + 1,
                              pair[1]: (int(planet_signs[pair[1]]) % 12) + 1},
                })
    pairs.sort(key=lambda d: d["planets"])
    return pairs


# ---------------------------------------------------------------------------
# Doshas
# ---------------------------------------------------------------------------
def mangal_dosha_from_house(mars_house: int, *, include_second: bool = True) -> bool:
    """Is Mars in a Manglik house? `include_second` toggles the disputed 2nd."""
    house_set = MANGAL_HOUSES_WITH_SECOND if include_second else MANGAL_HOUSES_WITHOUT_SECOND
    return int(mars_house) in house_set


def mangal_dosha(
    mars_sign: int,
    reference_signs: Dict[str, int],
    *,
    include_second: bool = True,
) -> Dict[str, object]:
    """Evaluate Manglik/Kuja dosha of Mars from EACH available reference
    (lagna/moon/venus) so the genuine inter-reference disagreement is visible.
    The result is intentionally per-reference, never collapsed to a single
    verdict."""
    house_set = (MANGAL_HOUSES_WITH_SECOND if include_second
                 else MANGAL_HOUSES_WITHOUT_SECOND)
    per_reference: Dict[str, object] = {}
    for ref in MANGAL_REFERENCES:
        if ref == "lagna":
            key = "ascendant"
        else:
            key = ref
        if key not in reference_signs:
            continue
        h = house_from(reference_signs[key], mars_sign)
        per_reference[ref] = {"mars_house": h, "manglik": h in house_set}
    return {
        "house_set": list(house_set),
        "include_second": include_second,
        "per_reference": per_reference,
    }


def kaal_sarp(rahu_longitude: float, ketu_longitude: float,
              classical_longitudes: Dict[str, float]) -> Dict[str, object]:
    """Kaal-Sarp: all seven classical planets hemmed within one semicircle of
    the Rahu-Ketu axis. Reported with the side and a boundary flag when any
    planet sits exactly on a node. VALIDITY of this dosha is itself disputed —
    flagged in conventions()."""
    r = vm.normalize_longitude(rahu_longitude)
    deltas = {}
    for body in CLASSICAL_GRAHAS:
        if body not in classical_longitudes:
            return {"present": None, "reason": f"missing {body} longitude",
                    "determinable": False}
        deltas[body] = vm.normalize_longitude(classical_longitudes[body] - r)
    vals = list(deltas.values())
    eps = 1e-9
    hemmed_rahu_to_ketu = all(0.0 <= d <= 180.0 + eps for d in vals)
    hemmed_ketu_to_rahu = all(d <= eps or 180.0 - eps <= d < 360.0 for d in vals)
    boundary = any(d <= eps or abs(d - 180.0) <= 1e-6 for d in vals)
    if hemmed_rahu_to_ketu:
        side: Optional[str] = "rahu_to_ketu"
    elif hemmed_ketu_to_rahu:
        side = "ketu_to_rahu"
    else:
        side = None
    return {
        "present": side is not None,
        "determinable": True,
        "side": side,
        "boundary_conjunction": boundary,
    }


# ---------------------------------------------------------------------------
# Conventions
# ---------------------------------------------------------------------------
def conventions() -> Dict[str, object]:
    """Machine-readable description of scope, tiers and verification status."""
    return {
        "system": "parashari_yoga_dosha_detection",
        "scope": (
            "structural PRESENCE of named classical yogas/doshas over a natal "
            "chart; NO interpretation of life effects (that is the reviewed "
            "rule/AI layer). Rahu/Ketu have no sign lordship (excluded from "
            "lordship detectors) and are used only as the Kaal-Sarp axis."
        ),
        "detected": {
            "pancha_mahapurusha": "Ruchaka/Bhadra/Hamsa/Malavya/Sasa — own/exalted graha in a kendra from Lagna",
            "gaja_kesari": "Jupiter in a kendra from the Moon",
            "budha_aditya": "Sun+Mercury same sign (conjunction)",
            "chandra_mangala": "Moon+Mars same sign (conjunction)",
            "sunapha_anapha_durudhara": "star-planets in 2nd/12th/both from the Moon",
            "kemadruma": "Moon isolated (2nd, 12th and own sign empty)",
            "adhi": "benefics (Jup/Ven/Merc) in 6th/7th/8th from the Moon",
            "parivartana": "mutual sign exchange between two classical grahas",
            "mangal_dosha": "Mars in a Manglik house from lagna/moon/venus",
            "kaal_sarp": "all seven classical planets hemmed by the Rahu-Ketu axis",
        },
        "undisputed_asserted": [
            "kendra houses 1/4/7/10 (and the 12-house partition)",
            "Pancha-Mahapurusha planet->yoga map (five non-luminary grahas)",
            "sign lordship derived from vedic_math.RASHIS (single source of truth)",
        ],
        "convention_flagged": [
            "Mangal-dosha house set (2nd house included by default) and reference body (lagna/moon/venus all reported)",
            "node inclusion in the Moon-based yogas (default OFF)",
            "Kaal-Sarp validity is itself disputed; partial/complete distinction and node-conjunction boundary flagged",
            "Budha-Aditya combustion caveat (Mercury often combust near the Sun)",
            "Adhi-yoga strictness (all-three-houses vs any); both reported",
            "Chandra-Mangala/Budha-Aditya conjunction-only (mutual-aspect variants not detected)",
        ],
        "deferred": [
            {"name": "Raja yogas", "reason": "need full kendra/trikona house-lordship-chain classification whose membership varies by source"},
            {"name": "Dhana yogas", "reason": "need 2/5/9/11 lordship-chain classification; source-dependent"},
            {"name": "Neecha Bhanga Raja Yoga", "reason": "many competing debilitation-cancellation rules"},
            {"name": "Sade Sati", "reason": "a Saturn TRANSIT phenomenon — belongs to the gochara layer, not the natal chart"},
        ],
        "verification": (
            "The UNDISPUTED tier (kendra houses, Mahapurusha map, sign "
            "lordship) is asserted at import. Every convention-flagged detector "
            "is reproduced from documented classical sources and — per Astrova's "
            "rule that single-source recall is NOT verification — remains PENDING "
            "stage-1 independent cross-check against trusted Jyotish software "
            "configured with the SAME conventions before production trust. "
            "Deferred yogas are never fabricated. No detector is LLM-derived."
        ),
        "unit": "boolean presence + structural detail (houses/signs/participants)",
    }
