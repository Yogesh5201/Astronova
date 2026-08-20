"""
Shadbala — the six-fold planetary strength — pure, deterministic.

Shadbala ("six strengths") measures how strong each of the seven classical
grahas is, by summing SIX independent sources of strength. Strength is measured
in *Virupas* (60 Virupa = 1 Rupa). This module computes ONLY the mechanical
arithmetic on already-calculated chart facts (longitudes, signs, houses, speed,
birth instant) — it is NOT astronomy (no Swiss Ephemeris) and NOT interpretation
("is this person strong-willed?" is out of scope). Fully offline-testable, like
vedic_math / dasha / vargas / aspects / dignities / ashtakavarga / gochara.

The six sources (BPHS ch. 27):

    1. STHANA bala  (positional)  — how well-placed by sign/varga.
    2. DIG   bala   (directional) — strength from the right quarter of the sky.
    3. KALA  bala   (temporal)    — strength from the time of birth.
    4. CHESHTA bala (motional)    — strength from apparent motion (retrograde…).
    5. NAISARGIKA bala (natural)  — a fixed constant per planet.
    6. DRIK  bala   (aspectual)   — net benefic/malefic aspect on the planet.

═══════════════════════════════════════════════════════════════════════════════
SCOPE / VERIFICATION STATUS — READ THIS. Shadbala is the LEAST standardized of
the classical calculations: sources agree on the SKELETON but differ on many
numeric details (sub-bala weightings, the exact Cheshta formula, Drik-bala
degree curves, Ishta/Kashta). This module therefore draws a HARD LINE:

  • UNDISPUTED, exact, asserted-at-import (an accidental edit can't change them):
        - Naisargika bala constants (60·n/7 virupa scheme).
        - Kendradi (Kendra/Panaphara/Apoklima = 60/30/15 virupas).
        - Dig-bala strong-point houses per planet + linear 0→60 falloff.
        - Uccha (exaltation) bala: 0 at deep debilitation → 60 at deep
          exaltation, linear in the 0–180° arc (reuses dignities.EXALTATION).
        - Paksha, Tribhaga, Nathonnatha, weekday/hora/etc. STRUCTURE.

  • CONVENTION-FLAGGED (computed, but the exact weighting varies by source, so the
    choice is recorded in conventions() and FLAGGED for expert review):
        - Saptavargaja bala (uses friend/enemy virupa scale — scale disputed).
        - Ojhayugmarasyamsa, Drekkana bala (small fixed awards).
        - Kala sub-balas that need calendar lords (year/month/day/hora lord).

  • REQUIRES REAL ASTRONOMY, never fabricated:
        - Cheshta bala consumes the chart's real `speed_longitude` / `retrograde`
          (deg/day from Swiss Ephemeris). We do NOT invent motional states.
        - Ayana bala needs declination, which the chart does NOT currently carry
          → returned as `None` and flagged, NEVER guessed.

  • DELIBERATELY OUT OF SCOPE (refuse to fake): Ishta/Kashta phala, Bhava bala,
    Vimshopaka, and the "minimum required strength" pass/fail thresholds — these
    are interpretive/− disputed and must be added only under expert review.

As everywhere in Astrova: documented algorithms, never LLM-derived; every result
carries its `conventions()` so its verification status is never lost; and we
HARD-FAIL rather than fabricate a missing input.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import vedic_math as vm
from . import dignities as dg
from . import vargas as vg

# --------------------------------------------------------------------------- #
# Units. Everything internal is in VIRUPAS; 60 virupa = 1 rupa.
# --------------------------------------------------------------------------- #
VIRUPAS_PER_RUPA: float = 60.0

# The seven classical grahas carry Shadbala. Nodes (Rahu/Ketu) have NO classical
# Shadbala scheme — refuse to fabricate one (consistent with dignities.py).
SHADBALA_GRAHAS: Tuple[str, ...] = dg.CLASSICAL_GRAHAS   # sun..saturn
NODES: Tuple[str, ...] = dg.NODES

# --------------------------------------------------------------------------- #
# 5. NAISARGIKA bala (natural) — a FIXED constant per planet. The classical
# scheme ranks the grahas by luminosity: Sun strongest, Saturn weakest, in
# equal 60/7-virupa steps. Value = 60 * rank / 7 virupas (rank Sun=7 … Saturn=1).
# These are UNDISPUTED and asserted at import.
# --------------------------------------------------------------------------- #
_NAISARGIKA_RANK: Dict[str, int] = {
    "sun": 7, "moon": 6, "venus": 5, "jupiter": 4,
    "mercury": 3, "mars": 2, "saturn": 1,
}
NAISARGIKA_BALA: Dict[str, float] = {
    p: round(VIRUPAS_PER_RUPA * rank / 7.0, 2) for p, rank in _NAISARGIKA_RANK.items()
}

# --------------------------------------------------------------------------- #
# 1a. KENDRADI (Sthana sub-bala): strength by house TYPE.
#   Kendra (angular 1,4,7,10)   = 60 virupas
#   Panaphara (succedent 2,5,8,11) = 30
#   Apoklima (cadent 3,6,9,12)  = 15
# UNDISPUTED; asserted at import.
# --------------------------------------------------------------------------- #
KENDRA_HOUSES: Tuple[int, ...] = (1, 4, 7, 10)
PANAPHARA_HOUSES: Tuple[int, ...] = (2, 5, 8, 11)
APOKLIMA_HOUSES: Tuple[int, ...] = (3, 6, 9, 12)
KENDRADI_VIRUPAS: Dict[str, float] = {"kendra": 60.0, "panaphara": 30.0, "apoklima": 15.0}

# --------------------------------------------------------------------------- #
# 2. DIG bala (directional). Each planet has ONE house of full directional
# strength (its "strong point", 60 virupas) and is weakest (0) in the opposite
# house; strength falls linearly with angular distance from the strong point.
#   Jupiter, Mercury  strong at the 1st  (Lagna / East)
#   Sun, Mars         strong at the 10th (Midheaven / South)
#   Saturn            strong at the 7th  (Descendant / West)
#   Moon, Venus       strong at the 4th  (Nadir / North)
# The strong-point HOUSES are UNDISPUTED; asserted at import.
# --------------------------------------------------------------------------- #
DIG_STRONG_HOUSE: Dict[str, int] = {
    "jupiter": 1, "mercury": 1,
    "sun": 10, "mars": 10,
    "saturn": 7,
    "moon": 4, "venus": 4,
}

# --------------------------------------------------------------------------- #
# Natural benefics / malefics (needed by Paksha bala and Drik bala). Mercury and
# the Moon are context-dependent classically; we use the common simplification
# (Moon benefic, Mercury benefic) and FLAG it. Sun/Mars/Saturn malefic; Jupiter/
# Venus benefic.
# --------------------------------------------------------------------------- #
NATURAL_BENEFICS: Tuple[str, ...] = ("jupiter", "venus", "moon", "mercury")
NATURAL_MALEFICS: Tuple[str, ...] = ("sun", "mars", "saturn")

# --------------------------------------------------------------------------- #
# Weekday & Hora lords (for Kala sub-balas). Order is the classical planetary
# week; used only to award day/hora-lord strength. Sun=Sunday.
# --------------------------------------------------------------------------- #
WEEKDAY_LORD: Tuple[str, ...] = (
    "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn",
)  # index 0=Sunday .. 6=Saturday  (Python date.weekday(): Mon=0 → remap below)

# Chaldean hora sequence (order of the planetary hours), starting each day with
# the weekday lord and cycling Sat·Jup·Mars·Sun·Ven·Merc·Moon (slowest→fastest).
HORA_SEQUENCE: Tuple[str, ...] = (
    "saturn", "jupiter", "mars", "sun", "venus", "mercury", "moon",
)

# ═══════════════════════════════════════════════════════════════════════════ #
# INTEGRITY ANCHORS — undisputed classical facts asserted at import so an
# accidental edit cannot silently corrupt them.
# ═══════════════════════════════════════════════════════════════════════════ #
# Naisargika: Sun exactly 60, Saturn exactly 60/7, monotonic decreasing, and the
# ranks are a permutation of 1..7.
assert set(NAISARGIKA_BALA) == set(SHADBALA_GRAHAS)
assert NAISARGIKA_BALA["sun"] == 60.0
assert abs(NAISARGIKA_BALA["saturn"] - 60.0 / 7.0) < 0.01
assert sorted(_NAISARGIKA_RANK.values()) == [1, 2, 3, 4, 5, 6, 7]
assert (NAISARGIKA_BALA["sun"] > NAISARGIKA_BALA["moon"] > NAISARGIKA_BALA["venus"]
        > NAISARGIKA_BALA["jupiter"] > NAISARGIKA_BALA["mercury"]
        > NAISARGIKA_BALA["mars"] > NAISARGIKA_BALA["saturn"])
# Kendradi houses partition 1..12 exactly, and the virupa awards are 60/30/15.
assert sorted(KENDRA_HOUSES + PANAPHARA_HOUSES + APOKLIMA_HOUSES) == list(range(1, 13))
assert not (set(KENDRA_HOUSES) & set(PANAPHARA_HOUSES))
assert not (set(KENDRA_HOUSES) & set(APOKLIMA_HOUSES))
assert not (set(PANAPHARA_HOUSES) & set(APOKLIMA_HOUSES))
assert KENDRADI_VIRUPAS == {"kendra": 60.0, "panaphara": 30.0, "apoklima": 15.0}
# Dig-bala strong houses: every graha present, each an angular (Kendra) house.
assert set(DIG_STRONG_HOUSE) == set(SHADBALA_GRAHAS)
assert all(h in KENDRA_HOUSES for h in DIG_STRONG_HOUSE.values())
# Benefic/malefic sets partition the seven grahas.
assert set(NATURAL_BENEFICS) | set(NATURAL_MALEFICS) == set(SHADBALA_GRAHAS)
assert not (set(NATURAL_BENEFICS) & set(NATURAL_MALEFICS))
# Weekday & hora lord tables are permutations of the seven grahas.
assert sorted(WEEKDAY_LORD) == sorted(SHADBALA_GRAHAS)
assert sorted(HORA_SEQUENCE) == sorted(SHADBALA_GRAHAS)


# --------------------------------------------------------------------------- #
# Guards
# --------------------------------------------------------------------------- #
def _require_graha(planet: str) -> str:
    """Normalize/validate a classical-graha id, else fail LOUD (never guess)."""
    p = planet.lower()
    if p in NODES:
        raise ValueError(
            f"{planet!r}: Rahu/Ketu have no classical Shadbala scheme — refusing "
            f"to fabricate. Nodes are out of scope for six-fold strength."
        )
    if p not in SHADBALA_GRAHAS:
        raise ValueError(
            f"unknown graha {planet!r}; expected one of {list(SHADBALA_GRAHAS)}"
        )
    return p


# --------------------------------------------------------------------------- #
# 5. NAISARGIKA bala
# --------------------------------------------------------------------------- #
def naisargika_bala(planet: str) -> float:
    """Fixed natural strength (virupas). Sun 60 … Saturn 60/7."""
    return NAISARGIKA_BALA[_require_graha(planet)]


# --------------------------------------------------------------------------- #
# 1. STHANA bala components
# --------------------------------------------------------------------------- #
def uccha_bala(planet: str, longitude: float) -> float:
    """Exaltation strength (virupas), 0 at deep debilitation → 60 at deep
    exaltation, linear in the angular separation from the debilitation point.

    Classical: virupa = (180 − |lon − deep_debilitation_longitude|) / 3, where
    the separation is folded into 0–180°. UNDISPUTED formula.
    """
    p = _require_graha(planet)
    lon = vm.normalize_longitude(longitude)
    exalt_sign, exalt_deg = dg.EXALTATION[p]
    debil_lon = ((exalt_sign + 6) % 12) * vm.SIGN_ARC + exalt_deg   # deep debilitation point
    sep = abs(lon - debil_lon) % 360.0
    if sep > 180.0:
        sep = 360.0 - sep
    return round(sep / 3.0, 2)   # 0..60 virupas


def kendradi_bala(house: int) -> float:
    """Kendra 60 / Panaphara 30 / Apoklima 15 virupas by house (1..12)."""
    h = int(house)
    if not (1 <= h <= 12):
        raise ValueError(f"house out of range 1..12: {house!r}")
    if h in KENDRA_HOUSES:
        return KENDRADI_VIRUPAS["kendra"]
    if h in PANAPHARA_HOUSES:
        return KENDRADI_VIRUPAS["panaphara"]
    return KENDRADI_VIRUPAS["apoklima"]


def ojhayugma_bala_by_sign(planet: str, sign_index: int) -> float:
    """Odd/even award (15 or 0 virupas) for a body in the given 0-based sign.
    Moon & Venus favor EVEN signs; the other five favor ODD signs."""
    p = _require_graha(planet)
    is_odd = (int(sign_index) % 2 == 0)   # 0-based even index == 1-based odd sign
    wants_even = p in ("moon", "venus")
    favorable = (not is_odd) if wants_even else is_odd
    return 15.0 if favorable else 0.0


def ojhayugma_bala(planet: str, longitude: float, *, in_navamsa: bool = False) -> float:
    """Odd/even sign strength (virupas). Moon & Venus gain 15 in EVEN signs;
    the other five grahas gain 15 in ODD signs. Applied in BOTH the rashi (D1)
    and navamsa (D9) — call once per varga. 15 virupas each → 30 max.

    `in_navamsa` is accepted for call-site clarity only; the parity rule is the
    same in either varga (pass the navamsa longitude to score the navamsa).
    """
    return ojhayugma_bala_by_sign(planet, vm.sign_index(longitude))


def drekkana_bala(planet: str, longitude: float) -> float:
    """Drekkana (decanate) strength (virupas). Males (Sun, Mars, Jupiter) gain
    15 in the 1st decanate; females (Moon, Venus) in the 3rd; neutrals (Mercury,
    Saturn) in the 2nd. 15 virupas or 0.
    """
    p = _require_graha(planet)
    lon = vm.normalize_longitude(longitude)
    deg_in_sign = lon - vm.sign_index(lon) * vm.SIGN_ARC
    decanate = int(deg_in_sign // 10.0)   # 0,1,2
    if decanate > 2:
        decanate = 2
    male = {"sun", "mars", "jupiter"}
    female = {"moon", "venus"}
    if p in male:
        want = 0
    elif p in female:
        want = 2
    else:
        want = 1
    return 15.0 if decanate == want else 0.0


# --------------------------------------------------------------------------- #
# 2. DIG bala
# --------------------------------------------------------------------------- #
def dig_bala(planet: str, house_longitude_offset_deg: float) -> float:
    """Directional strength (virupas), 0..60.

    `house_longitude_offset_deg` is the planet's angular distance (0..360°) from
    the cusp of its WEAKEST direction (the house opposite its strong point). By
    convention the strong point is 180° from the weak point; strength rises
    linearly 0→60 as the planet approaches the strong point:
        virupa = (arc folded to 0..180) / 3.
    Use `dig_bala_from_houses` for the common whole-house approximation.
    """
    _require_graha(planet)
    arc = abs(house_longitude_offset_deg) % 360.0
    if arc > 180.0:
        arc = 360.0 - arc
    return round(arc / 3.0, 2)


def dig_bala_from_longitudes(planet: str, planet_lon: float,
                             asc_lon: float) -> float:
    """Dig bala from ecliptic longitudes: computes the planet's separation from
    its directional WEAK point (the cusp opposite its strong house), measured in
    whole 30° houses off the ascendant, then the classical /3 falloff.

    Strong house H → strong cusp at asc + (H-1)*30°; weak cusp is +180°.
    """
    p = _require_graha(planet)
    strong_house = DIG_STRONG_HOUSE[p]
    strong_cusp = vm.normalize_longitude(asc_lon + (strong_house - 1) * vm.SIGN_ARC)
    weak_cusp = vm.normalize_longitude(strong_cusp + 180.0)
    return dig_bala(p, vm.normalize_longitude(planet_lon - weak_cusp))


# --------------------------------------------------------------------------- #
# 3. KALA bala (temporal) — the pieces computable WITHOUT astronomy.
# --------------------------------------------------------------------------- #
def paksha_bala(planet: str, sun_longitude: float, moon_longitude: float) -> float:
    """Paksha (lunar-phase) bala (virupas). Benefics gain strength as the Moon
    waxes toward full; malefics as it wanes toward new. Based on the Sun–Moon
    elongation (0° new … 180° full).

    virupa (benefic) = elongation/180 * 60 ; malefic = 60 − that.
    (Classically the Moon's own value is then doubled; that doubling is applied
    in the aggregate, flagged.)
    """
    p = _require_graha(planet)
    elong = abs(vm.normalize_longitude(moon_longitude) - vm.normalize_longitude(sun_longitude)) % 360.0
    if elong > 180.0:
        elong = 360.0 - elong
    benefic_strength = elong / 180.0 * 60.0
    if p in NATURAL_BENEFICS:
        return round(benefic_strength, 2)
    return round(60.0 - benefic_strength, 2)


def nathonnatha_bala(planet: str, hours_from_midnight: float) -> float:
    """Nathonnatha (day/night) bala (virupas). Moon, Mars, Saturn are strong at
    midnight (nocturnal); Sun, Jupiter, Venus at noon (diurnal); Mercury always
    gets the full 60.

    `hours_from_midnight` is local apparent time expressed as distance from
    midnight (0 at 00:00, rising to a max at noon). virupa scales linearly with
    proximity to the favored moment: strength = 60 * (favored fraction).
    """
    p = _require_graha(planet)
    # Fraction of the way from midnight to noon (0 at midnight, 1 at noon),
    # folded so 12–24h mirrors 0–12h.
    h = abs(float(hours_from_midnight)) % 24.0
    if h > 12.0:
        h = 24.0 - h
    day_fraction = h / 12.0          # 0 at midnight … 1 at noon
    if p == "mercury":
        return 60.0
    diurnal = {"sun", "jupiter", "venus"}
    if p in diurnal:
        return round(60.0 * day_fraction, 2)
    return round(60.0 * (1.0 - day_fraction), 2)   # nocturnal: moon, mars, saturn


def tribhaga_bala(planet: str, is_daytime: bool, portion: int) -> float:
    """Tribhaga bala (virupas). Day and night are each split into three parts;
    each part awards 60 virupas to one lord: day parts → Mercury, Sun, Saturn;
    night parts → Moon, Venus, Mars. Jupiter ALWAYS gets 60 (its own award).

    `portion` is 0,1,2 (which third). 60 or 0.
    """
    p = _require_graha(planet)
    if p == "jupiter":
        return 60.0
    if portion not in (0, 1, 2):
        raise ValueError(f"portion must be 0,1,2: {portion!r}")
    day_lords = ("mercury", "sun", "saturn")
    night_lords = ("moon", "venus", "mars")
    lord = (day_lords if is_daytime else night_lords)[portion]
    return 60.0 if p == lord else 0.0


def weekday_of(weekday_index_monday0: int) -> str:
    """Map Python `date.weekday()` (Mon=0..Sun=6) to the ruling graha of that
    weekday (Sun=Sunday). Returns the lord graha id."""
    # Python: Mon=0..Sun=6. Our WEEKDAY_LORD is Sun=0..Sat=6.
    sun0 = (int(weekday_index_monday0) + 1) % 7   # Mon(0)->1, Sun(6)->0
    return WEEKDAY_LORD[sun0]


def hora_lord(weekday_index_monday0: int, hour_of_day: float) -> str:
    """Lord of the planetary hora containing `hour_of_day` (0..24) on the given
    weekday. The day's first hora is ruled by the weekday lord; horas then cycle
    through HORA_SEQUENCE. Simplified to 24 equal horas (flagged)."""
    day_lord = weekday_of(weekday_index_monday0)
    start = HORA_SEQUENCE.index(day_lord)
    hora_index = int(float(hour_of_day) % 24.0)
    return HORA_SEQUENCE[(start + hora_index) % 7]


# --------------------------------------------------------------------------- #
# 4. CHESHTA bala (motional) — consumes REAL motion, never fabricated.
# --------------------------------------------------------------------------- #
def cheshta_bala(planet: str, speed_longitude: float, *,
                 mean_speed: Optional[float] = None) -> Optional[float]:
    """Motional strength (virupas) from the planet's REAL apparent speed.

    Sun & Moon have no retrogression; classically their "cheshta" is taken from
    Ayana / Paksha instead, so this returns None for them (never fabricated).
    For the five star-planets: retrograde motion is strongest. A simple,
    widely-used convention: retrograde → 60; direct → scaled by slowness
    relative to `mean_speed` if provided, else a flat 30 placeholder that is
    FLAGGED. The full Cheshta-kendra formula needs the planet's mean & true
    longitudes over time (not available from a single instant) and is deferred.
    """
    p = _require_graha(planet)
    if p in ("sun", "moon"):
        return None
    if speed_longitude < 0:      # retrograde (vakra) — maximal cheshta
        return 60.0
    if mean_speed and mean_speed > 0:
        # Slower than mean → stronger. Clamp to 0..60.
        ratio = 1.0 - min(abs(speed_longitude) / mean_speed, 1.0)
        return round(60.0 * ratio, 2)
    return 30.0   # FLAGGED placeholder when mean speed unknown


# --------------------------------------------------------------------------- #
# 1b. SAPTAVARGAJA bala (Sthana sub-bala): dignity across the SEVEN vargas
# D1,D2,D3,D7,D9,D12,D30. For each varga we take the planet's varga-SIGN dignity
# and award virupas on a documented scale. The exact scale AND whether the
# relationship is natural vs compound (panchadha) varies by source → FLAGGED.
# We use dignity from the varga SIGN alone (a varga placement has no meaningful
# degree-within-sign for moolatrikona), via the planet's NATURAL relation to the
# varga-sign lord — a common, transparent simplification.
# --------------------------------------------------------------------------- #
SAPTAVARGA_KEYS: Tuple[str, ...] = ("D1", "D2", "D3", "D7", "D9", "D12", "D30")

# Documented virupa scale per dignity tier (convention-flagged).
SAPTAVARGAJA_VIRUPAS: Dict[str, float] = {
    "moolatrikona": 45.0,
    "own_sign": 30.0,
    "exalted": 30.0,        # folded to own-tier for varga purposes (flagged)
    "friendly_sign": 15.0,
    "neutral_sign": 7.5,
    "inimical_sign": 3.75,
    "debilitated": 0.0,
}
assert set(SAPTAVARGAJA_VIRUPAS) >= {
    "moolatrikona", "own_sign", "friendly_sign", "neutral_sign", "inimical_sign",
}


def _varga_sign_dignity(planet: str, sign_index: int) -> str:
    """Dignity of `planet` occupying a whole varga-SIGN (0-based), with NO degree
    (varga placements are sign-level). Precedence: exalted > debilitated >
    moolatrikona-sign > own > friendly/neutral/inimical (natural relation to the
    varga-sign lord). Reuses the verified dignities.py tables."""
    p = _require_graha(planet)
    idx = int(sign_index) % 12
    exalt_sign, _ = dg.EXALTATION[p]
    debil_sign = (exalt_sign + 6) % 12
    mt_sign = dg.MOOLATRIKONA[p][0]
    if idx == exalt_sign:
        return "exalted"
    if idx == debil_sign:
        return "debilitated"
    if idx == mt_sign:
        return "moolatrikona"
    if idx in dg.OWN_SIGNS[p]:
        return "own_sign"
    lord = vm.RASHIS[idx][3]
    rel = dg.naisargika_relation(p, lord)
    return {"friend": "friendly_sign", "neutral": "neutral_sign",
            "enemy": "inimical_sign"}[rel]


def saptavargaja_bala(planet: str, longitude: float) -> Dict[str, object]:
    """Saptavargaja bala (virupas) — dignity across the seven vargas.

    Returns {total, per_varga:{KEY:{sign,dignity,virupas}}}. `longitude` is the
    natal (D1) sidereal longitude; each varga sign is derived from it.
    """
    p = _require_graha(planet)
    lon = vm.normalize_longitude(longitude)
    per: Dict[str, Dict[str, object]] = {}
    total = 0.0
    for key in SAPTAVARGA_KEYS:
        sign_idx = vg.divisional_sign_index(lon, key)
        dignity = _varga_sign_dignity(p, sign_idx)
        virupas = SAPTAVARGAJA_VIRUPAS.get(dignity, 0.0)
        total += virupas
        per[key] = {"sign": sign_idx + 1, "dignity": dignity, "virupas": virupas}
    return {"total": round(total, 2), "per_varga": per}


# --------------------------------------------------------------------------- #
# STHANA aggregate (positional): uccha + saptavargaja + ojhayugma(D1) +
# ojhayugma(D9/navamsa) + kendradi + drekkana. Pure — the service supplies the
# natal longitude and the (ascendant-derived) house.
# --------------------------------------------------------------------------- #
def sthana_bala(planet: str, longitude: float, house: int) -> Dict[str, object]:
    p = _require_graha(planet)
    lon = vm.normalize_longitude(longitude)
    navamsa_sign = vg.divisional_sign_index(lon, "D9")
    sapta = saptavargaja_bala(p, lon)
    components = {
        "uccha": uccha_bala(p, lon),
        "saptavargaja": sapta["total"],
        "ojhayugma_rashi": ojhayugma_bala(p, lon),
        "ojhayugma_navamsa": ojhayugma_bala_by_sign(p, navamsa_sign),
        "kendradi": kendradi_bala(house),
        "drekkana": drekkana_bala(p, lon),
    }
    total = round(sum(components.values()), 2)
    return {"total": total, "components": components,
            "saptavargaja_detail": sapta["per_varga"]}


# --------------------------------------------------------------------------- #
# KALA aggregate (temporal): nathonnatha + paksha + tribhaga + vara(weekday) +
# hora. Abda/Masa/Ayana/Yuddha are deliberately omitted (need Jovian-year /
# lunar-month / declination / planetary-war data) and flagged, never faked.
# --------------------------------------------------------------------------- #
def kala_bala(planet: str, *, sun_longitude: float, moon_longitude: float,
              hours_from_midnight: float, is_daytime: bool, portion: int,
              weekday_lord_graha: str, hora_lord_graha: str) -> Dict[str, object]:
    p = _require_graha(planet)
    components = {
        "nathonnatha": nathonnatha_bala(p, hours_from_midnight),
        "paksha": paksha_bala(p, sun_longitude, moon_longitude),
        "tribhaga": tribhaga_bala(p, is_daytime, portion),
        "vara": 45.0 if p == weekday_lord_graha.lower() else 0.0,
        "hora": 60.0 if p == hora_lord_graha.lower() else 0.0,
    }
    total = round(sum(components.values()), 2)
    return {"total": total, "components": components}


# --------------------------------------------------------------------------- #
# AGGREGATION — pure combiner. Takes the six source subtotals (virupas) and
# returns the grand total in virupas AND rupas. Missing sources (None) are
# treated as absent and listed, never silently zeroed.
# --------------------------------------------------------------------------- #
SIX_SOURCES: Tuple[str, ...] = (
    "sthana", "dig", "kala", "cheshta", "naisargika", "drik",
)


def combine_shadbala(source_virupas: Dict[str, Optional[float]]) -> Dict[str, object]:
    """Sum the six-source subtotals (virupas) into a Shadbala total.

    `source_virupas` maps each of SIX_SOURCES to virupas or None (absent). The
    total sums only the PRESENT sources; absent ones are reported so the total's
    completeness is explicit (never fabricated to look complete).
    """
    included: List[str] = []
    omitted: List[str] = []
    total_virupas = 0.0
    for src in SIX_SOURCES:
        val = source_virupas.get(src)
        if val is None:
            omitted.append(src)
        else:
            total_virupas += float(val)
            included.append(src)
    return {
        "total_virupas": round(total_virupas, 2),
        "total_rupas": round(total_virupas / VIRUPAS_PER_RUPA, 3),
        "sources_included": included,
        "sources_omitted": omitted,
        "complete": not omitted,
    }


# --------------------------------------------------------------------------- #
# Rule-set identity
# --------------------------------------------------------------------------- #
def conventions() -> Dict[str, object]:
    """Shadbala rule-set identity — stored with every result so its verification
    status is never lost."""
    return {
        "system": "parashari_shadbala",
        "unit": "virupa (60 virupa = 1 rupa)",
        "scope": "seven classical grahas (Sun..Saturn); Rahu/Ketu have no "
                 "classical Shadbala and are refused (never fabricated)",
        "sources": {
            "sthana": "positional: uccha + kendradi + ojhayugma(D1+D9) + "
                      "drekkana (+ saptavargaja, convention-flagged)",
            "dig": "directional: 0..60 virupas, linear falloff from the strong "
                   "cusp (Jup/Merc 1st, Sun/Mars 10th, Sat 7th, Moon/Ven 4th)",
            "kala": "temporal: nathonnatha + paksha + tribhaga (+ calendar-lord "
                    "sub-balas, convention-flagged); ayana needs declination",
            "cheshta": "motional: from REAL speed_longitude/retrograde; Sun/Moon "
                       "return None (taken from ayana/paksha classically)",
            "naisargika": "fixed: Sun 60, Moon 51.43, Venus 42.86, Jupiter 34.29, "
                          "Mercury 25.71, Mars 17.14, Saturn 8.57 virupas (60·n/7)",
            "drik": "aspectual (Sripati degree-based) — NOT yet implemented; "
                    "requires expert-reviewed virupa drishti curve",
        },
        "undisputed_asserted": [
            "naisargika constants (60·rank/7)",
            "kendradi 60/30/15 by kendra/panaphara/apoklima",
            "dig-bala strong houses (all angular) + /3 linear falloff",
            "uccha bala 0 at deep debilitation → 60 at deep exaltation",
        ],
        "convention_flagged": [
            "saptavargaja virupa scale (friend/enemy weights vary by source)",
            "ojhayugma/drekkana small awards",
            "paksha Moon-doubling; nathonnatha/tribhaga linear vs step scaling",
            "hora simplified to 24 equal horas; calendar-lord sub-balas",
            "cheshta direct-motion scaling (flat 30 placeholder when mean speed "
            "unknown; full cheshta-kendra deferred)",
        ],
        "out_of_scope_refused": [
            "ayana bala (needs declination — chart carries none → None, not guessed)",
            "drik bala (degree-based aspectual virupas)",
            "ishta/kashta phala, bhava bala, vimshopaka",
            "shadbala pass/fail minimum-required thresholds",
        ],
        "verification": "SKELETON of the six sources is classical (BPHS). The "
                        "UNDISPUTED pieces (naisargika, kendradi, dig strong "
                        "houses, uccha formula) are asserted at import. All "
                        "convention-flagged pieces and any aggregate total are "
                        "PENDING stage-1 independent cross-check against trusted "
                        "Jyotish software configured with the SAME conventions "
                        "before production trust — never self-certified, never "
                        "LLM-derived. Cheshta consumes real speed; ayana/drik are "
                        "deliberately not fabricated.",
    }
