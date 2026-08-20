"""
Planetary dignities & relationships (graha bala foundations) — pure, deterministic.

In Parashari (Vedic) astrology every graha has a *dignity* in each sign
(exalted, debilitated, moolatrikona, own, or friendly/neutral/inimical) and a
*relationship* to every other graha. These are the classical inputs to strength
(bala) and to interpretation. This module encodes ONLY the documented classical
data and the mechanical rules that combine them — it is integer/degree
arithmetic on a sidereal longitude, with NO Swiss Ephemeris dependency and NO
interpretation (fully offline-testable, like vedic_math / dasha / vargas /
aspects).

Three layers are computed here:

  1. SIGN dignity of a single planet (`dignity_at`):
        exalted > debilitated > moolatrikona > own sign (swakshetra) >
        friendly / neutral / inimical sign (by the planet's *natural* relation
        to that sign's lord). Precedence is highest-dignity-first.

  2. NATURAL (naisargika) relationship between two planets (`naisargika_relation`)
        — the permanent friend / neutral / enemy scheme. This is DIRECTED
        (asymmetric): e.g. the Moon treats Mercury as a friend, but Mercury
        treats the Moon as an enemy.

  3. TEMPORAL (tatkalika) relationship (`temporal_relation`) from the two
        planets' current signs, and the FIVE-FOLD compound (panchadha maitri,
        `compound_relation`) that blends natural + temporal into great-friend …
        great-enemy.

SCOPE / VERIFICATION STATUS — read this.
    * Restricted to the SEVEN classical grahas (Sun … Saturn). Rahu/Ketu (the
      nodes) have NO undisputed exaltation / own-sign / relationship scheme —
      sources disagree sharply — so this module refuses to fabricate one:
      passing a node raises `ValueError`. Node dignity is flagged out-of-scope /
      for expert review, never guessed.
    * Exaltation & debilitation SIGNS and their deep (paramoccha) degrees, and
      the OWN signs, are undisputed classical values (Brihat Parashara Hora
      Shastra) and are asserted at import so an accidental edit can't silently
      change them. Own signs are DERIVED from `vedic_math.RASHIS` lordships (one
      source of truth) and cross-checked against the classical expectation.
    * Moolatrikona SIGNS are undisputed; the exact DEGREE boundaries vary a
      little between sources (notably Mercury's start — 15° vs 16° — and the
      inclusive/exclusive edges). The widely-published values are used and the
      boundary variance is flagged in `conventions()` for expert review.
    * The naisargika (natural) relationship TABLE is the standard published
      scheme. An alternative *derivation* from moolatrikona-lord house counts
      exists and can yield minor variants; that ambiguity is noted, not silently
      resolved.
    * As everywhere in Astrova: documented algorithms, never LLM-derived, and
      the interpretation of a dignity ("what it means for the person") is NOT
      this module's job.
"""
from __future__ import annotations

from typing import Dict, FrozenSet, Tuple

from . import vedic_math as vm

# --------------------------------------------------------------------------- #
# The seven classical grahas. The nodes are deliberately excluded (see scope).
# --------------------------------------------------------------------------- #
CLASSICAL_GRAHAS: Tuple[str, ...] = (
    "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn",
)
NODES: Tuple[str, ...] = ("rahu", "ketu")   # out of scope for dignity (disputed)

# --------------------------------------------------------------------------- #
# Exaltation (uccha): the exaltation SIGN (0-based index) and the deep /
# maximum-exaltation (paramoccha) DEGREE within it. A planet anywhere in its
# exaltation sign is exalted; the degree is the point of deepest exaltation.
# Debilitation (neecha) is the opposite sign at the same degree.
# --------------------------------------------------------------------------- #
EXALTATION: Dict[str, Tuple[int, float]] = {
    "sun":     (0, 10.0),    # Aries 10°
    "moon":    (1, 3.0),     # Taurus 3°
    "mars":    (9, 28.0),    # Capricorn 28°
    "mercury": (5, 15.0),    # Virgo 15°
    "jupiter": (3, 5.0),     # Cancer 5°
    "venus":   (11, 27.0),   # Pisces 27°
    "saturn":  (6, 20.0),    # Libra 20°
}
# Debilitation = 7th sign from exaltation (opposite), identical degree.
DEBILITATION: Dict[str, Tuple[int, float]] = {
    p: ((sign + 6) % 12, deg) for p, (sign, deg) in EXALTATION.items()
}

# --------------------------------------------------------------------------- #
# Own signs (swakshetra) — DERIVED from sign lordships so there is a single
# source of truth (they can never drift from vedic_math.RASHIS).
# --------------------------------------------------------------------------- #
def _derive_own_signs() -> Dict[str, FrozenSet[int]]:
    acc: Dict[str, set] = {g: set() for g in CLASSICAL_GRAHAS}
    for idx, (_num, _en, _sk, lord) in enumerate(vm.RASHIS):
        acc.setdefault(lord, set()).add(idx)
    return {g: frozenset(s) for g, s in acc.items()}


OWN_SIGNS: Dict[str, FrozenSet[int]] = _derive_own_signs()

# --------------------------------------------------------------------------- #
# Moolatrikona: (sign index, start degree, end degree) — half-open [start, end).
# SIGN is undisputed; degree boundaries vary slightly between sources.
# --------------------------------------------------------------------------- #
MOOLATRIKONA: Dict[str, Tuple[int, float, float]] = {
    "sun":     (4, 0.0, 20.0),    # Leo 0°–20°
    "moon":    (1, 3.0, 30.0),    # Taurus 3°–30° (0–3° is the exaltation portion)
    "mars":    (0, 0.0, 12.0),    # Aries 0°–12°
    "mercury": (5, 15.0, 20.0),   # Virgo 15°–20°  (some sources: 16°–20°)
    "jupiter": (8, 0.0, 10.0),    # Sagittarius 0°–10°
    "venus":   (6, 0.0, 15.0),    # Libra 0°–15°
    "saturn":  (10, 0.0, 20.0),   # Aquarius 0°–20°
}

# --------------------------------------------------------------------------- #
# Natural (naisargika) relationships — DIRECTED. Neutrals are the complement
# (the three sets partition the other six planets for each planet).
# --------------------------------------------------------------------------- #
NAISARGIKA_FRIENDS: Dict[str, FrozenSet[str]] = {
    "sun":     frozenset({"moon", "mars", "jupiter"}),
    "moon":    frozenset({"sun", "mercury"}),
    "mars":    frozenset({"sun", "moon", "jupiter"}),
    "mercury": frozenset({"sun", "venus"}),
    "jupiter": frozenset({"sun", "moon", "mars"}),
    "venus":   frozenset({"mercury", "saturn"}),
    "saturn":  frozenset({"mercury", "venus"}),
}
NAISARGIKA_ENEMIES: Dict[str, FrozenSet[str]] = {
    "sun":     frozenset({"venus", "saturn"}),
    "moon":    frozenset(),
    "mars":    frozenset({"mercury"}),
    "mercury": frozenset({"moon"}),
    "jupiter": frozenset({"mercury", "venus"}),
    "venus":   frozenset({"sun", "moon"}),
    "saturn":  frozenset({"sun", "moon", "mars"}),
}

# Temporal (tatkalika): a planet in the 2/3/4/10/11/12 from another is its
# temporary FRIEND; in the 1/5/6/7/8/9 (the 1st = same sign included) its
# temporary ENEMY. Temporal relationships come out mutual.
TEMPORAL_FRIEND_HOUSES: FrozenSet[int] = frozenset({2, 3, 4, 10, 11, 12})

# Five-fold compound (panchadha maitri) score -> label.
PANCHADHA_LABELS: Dict[int, str] = {
    2: "great_friend",     # adhi mitra
    1: "friend",           # mitra
    0: "neutral",          # sama
    -1: "enemy",           # shatru
    -2: "great_enemy",     # adhi shatru
}

# --- integrity anchors: the undisputed classical facts, asserted at import --- #
assert set(EXALTATION) == set(CLASSICAL_GRAHAS)
assert EXALTATION["sun"] == (0, 10.0) and EXALTATION["jupiter"] == (3, 5.0)
assert EXALTATION["saturn"] == (6, 20.0) and EXALTATION["mars"] == (9, 28.0)
# Debilitation must be exactly the opposite sign at the same degree.
assert all(
    DEBILITATION[p][0] == (EXALTATION[p][0] + 6) % 12
    and DEBILITATION[p][1] == EXALTATION[p][1]
    for p in CLASSICAL_GRAHAS
)
# Own signs derived from RASHIS must match the classical assignment exactly.
assert OWN_SIGNS["sun"] == frozenset({4})                       # Leo
assert OWN_SIGNS["moon"] == frozenset({3})                      # Cancer
assert OWN_SIGNS["mars"] == frozenset({0, 7})                   # Aries, Scorpio
assert OWN_SIGNS["mercury"] == frozenset({2, 5})               # Gemini, Virgo
assert OWN_SIGNS["jupiter"] == frozenset({8, 11})              # Sagittarius, Pisces
assert OWN_SIGNS["venus"] == frozenset({1, 6})                 # Taurus, Libra
assert OWN_SIGNS["saturn"] == frozenset({9, 10})              # Capricorn, Aquarius
# Every classical planet's moolatrikona sign is one of its own signs (classical
# invariant) EXCEPT the Moon, whose moolatrikona (Taurus) is its exaltation sign.
assert all(
    MOOLATRIKONA[p][0] in OWN_SIGNS[p]
    for p in CLASSICAL_GRAHAS if p != "moon"
)
assert MOOLATRIKONA["moon"][0] == EXALTATION["moon"][0]        # Taurus
# Natural friends/enemies are disjoint, exclude self, and (with neutrals)
# partition the other six planets.
for _p in CLASSICAL_GRAHAS:
    assert _p not in NAISARGIKA_FRIENDS[_p]
    assert _p not in NAISARGIKA_ENEMIES[_p]
    assert not (NAISARGIKA_FRIENDS[_p] & NAISARGIKA_ENEMIES[_p])
    assert (NAISARGIKA_FRIENDS[_p] | NAISARGIKA_ENEMIES[_p]) <= set(CLASSICAL_GRAHAS)


# --------------------------------------------------------------------------- #
# Guards
# --------------------------------------------------------------------------- #
def _require_classical(planet: str) -> str:
    """Normalize and validate a classical-graha id, else fail LOUD (never guess).

    Rahu/Ketu are rejected on purpose: their dignities are genuinely disputed and
    Astrova will not fabricate astronomical/astrological data.
    """
    p = planet.lower()
    if p in NODES:
        raise ValueError(
            f"{planet!r}: nodal (Rahu/Ketu) dignities are disputed and out of "
            f"scope for this module — refusing to fabricate. Handle nodes with an "
            f"expert-reviewed convention if required."
        )
    if p not in CLASSICAL_GRAHAS:
        raise ValueError(
            f"unknown graha {planet!r}; expected one of {list(CLASSICAL_GRAHAS)}"
        )
    return p


# --------------------------------------------------------------------------- #
# Natural (naisargika) relationship
# --------------------------------------------------------------------------- #
def naisargika_relation(planet: str, other: str) -> str:
    """Natural relationship of `other` as seen BY `planet`: friend/neutral/enemy.

    Directed (asymmetric): `naisargika_relation('moon','mercury')` is 'friend'
    while `naisargika_relation('mercury','moon')` is 'enemy'.
    """
    p = _require_classical(planet)
    o = _require_classical(other)
    if p == o:
        raise ValueError("naisargika_relation needs two different planets")
    if o in NAISARGIKA_FRIENDS[p]:
        return "friend"
    if o in NAISARGIKA_ENEMIES[p]:
        return "enemy"
    return "neutral"


# --------------------------------------------------------------------------- #
# Single-planet SIGN dignity
# --------------------------------------------------------------------------- #
def dignity_at(planet: str, longitude: float) -> Dict[str, object]:
    """Classical dignity of `planet` at a sidereal `longitude`.

    Precedence (highest first): exalted, debilitated, moolatrikona, own sign,
    then friendly / neutral / inimical sign by the planet's NATURAL relation to
    the sign's lord.
    """
    p = _require_classical(planet)
    lon = vm.normalize_longitude(longitude)
    idx = vm.sign_index(lon)
    deg = round(lon - idx * vm.SIGN_ARC, 6)
    number, english, sanskrit, lord = vm.RASHIS[idx]

    exalt_sign, exalt_deg = EXALTATION[p]
    debil_sign, debil_deg = DEBILITATION[p]
    mt_sign, mt_start, mt_end = MOOLATRIKONA[p]

    relation_to_lord = None
    if idx == exalt_sign:
        dignity = "exalted"
    elif idx == debil_sign:
        dignity = "debilitated"
    elif idx == mt_sign and mt_start <= deg < mt_end:
        dignity = "moolatrikona"
    elif idx in OWN_SIGNS[p]:
        dignity = "own_sign"
    else:
        relation_to_lord = naisargika_relation(p, lord)
        dignity = {
            "friend": "friendly_sign",
            "neutral": "neutral_sign",
            "enemy": "inimical_sign",
        }[relation_to_lord]

    result: Dict[str, object] = {
        "planet": p,
        "longitude": lon,
        "sign": number,               # 1-based sign number
        "sign_name": english,
        "sign_sanskrit": sanskrit,
        "sign_lord": lord,
        "degree_in_sign": deg,
        "dignity": dignity,
        "deep_exaltation_degree": exalt_deg,
        "deep_debilitation_degree": debil_deg,
    }
    if relation_to_lord is not None:
        result["relation_to_sign_lord"] = relation_to_lord
    return result


# --------------------------------------------------------------------------- #
# Temporal (tatkalika) relationship + five-fold compound
# --------------------------------------------------------------------------- #
def houses_between(from_sign: int, to_sign: int) -> int:
    """Whole-sign house count from `from_sign` to `to_sign` (inclusive, 1..12)."""
    return ((int(to_sign) - int(from_sign)) % 12) + 1


def temporal_relation(planet_sign: int, other_sign: int) -> str:
    """Temporal (tatkalika) relationship of the body in `other_sign` as seen from
    `planet_sign`: 'friend' if it is in the 2/3/4/10/11/12, else 'enemy' (the
    1st — same sign — counts as enemy under the classical mechanical rule).
    """
    return "friend" if houses_between(planet_sign, other_sign) in TEMPORAL_FRIEND_HOUSES else "enemy"


def compound_relation(planet: str, other: str, planet_sign: int, other_sign: int) -> Dict[str, object]:
    """Five-fold (panchadha) compound relationship of `other` as seen by `planet`.

    Blends the NATURAL relation with the TEMPORAL relation for the given signs:
        natural   friend +1 / neutral 0 / enemy -1
        temporal  friend +1 / enemy -1
    Sum -> great_friend(+2), friend(+1), neutral(0), enemy(-1), great_enemy(-2).
    """
    p = _require_classical(planet)
    o = _require_classical(other)
    if p == o:
        raise ValueError("compound_relation needs two different planets")
    nat = naisargika_relation(p, o)
    tmp = temporal_relation(planet_sign, other_sign)
    score = {"friend": 1, "neutral": 0, "enemy": -1}[nat] + {"friend": 1, "enemy": -1}[tmp]
    return {
        "planet": p,
        "other": o,
        "natural": nat,
        "temporal": tmp,
        "score": score,
        "relation": PANCHADHA_LABELS[score],
    }


# --------------------------------------------------------------------------- #
# Rule-set identity
# --------------------------------------------------------------------------- #
def conventions() -> Dict[str, object]:
    """The dignity/relationship rule-set identity — stored with results so they
    are reproducible and their verification status is never lost."""
    return {
        "system": "parashari_graha_bala_dignities",
        "scope": "seven classical grahas (Sun..Saturn); Rahu/Ketu excluded",
        "exaltation": "planet in its exaltation SIGN is exalted; the stored "
                      "degree is the point of deepest exaltation (paramoccha)",
        "debilitation": "the 7th sign from exaltation, at the same degree",
        "own_sign": "swakshetra — derived from sign lordships (vedic_math.RASHIS)",
        "moolatrikona": "half-open [start, end) degree range within the stated sign",
        "dignity_precedence": [
            "exalted", "debilitated", "moolatrikona", "own_sign",
            "friendly_sign", "neutral_sign", "inimical_sign",
        ],
        "natural_relationship": "directed (asymmetric) friend/neutral/enemy; "
                                "neutrals are the complement of friends+enemies",
        "temporal_relationship": "body in the 2/3/4/10/11/12 from another is a "
                                 "temporary friend; 1/5/6/7/8/9 a temporary enemy "
                                 "(1st = same sign counts as enemy)",
        "compound_relationship": "panchadha maitri: natural(+1/0/-1) + "
                                 "temporal(+1/-1) -> great_friend..great_enemy",
        "nodes": {
            "convention": "out_of_scope",
            "note": "Rahu/Ketu exaltation/own-sign/relationship schemes are "
                    "genuinely disputed; this module refuses to fabricate them "
                    "(passing a node raises). Flagged for expert review.",
        },
        "verification": "Exaltation/debilitation signs & deep degrees, own signs, "
                        "and moolatrikona SIGNS are undisputed classical (BPHS) "
                        "values, asserted at import. Moolatrikona DEGREE boundaries "
                        "(notably Mercury's start) vary slightly between sources; "
                        "the natural-relationship table is the standard published "
                        "scheme (an alternative moolatrikona-lord derivation can "
                        "yield minor variants). Degree boundaries and any nodal "
                        "handling require expert confirmation before production "
                        "trust. Interpretation is out of scope.",
    }
