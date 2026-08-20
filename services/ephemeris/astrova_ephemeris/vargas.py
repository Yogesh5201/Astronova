"""
Divisional charts (Vargas) — pure deterministic sign transformations.

A varga (divisional chart) subdivides each 30° sign into N parts and maps each
part to a zodiac sign according to a fixed classical rule. This module computes
ONLY the resulting sign for a given sidereal longitude — it is arithmetic, not
astronomy and not interpretation. No Swiss Ephemeris dependency.

Scope: the Shodasavarga (the classical set of sixteen) —
    D1  Rashi           D9  Navamsa         D24 Chaturvimshamsha
    D2  Hora            D10 Dashamsha        D27 Bhamsha
    D3  Drekkana        D12 Dwadashamsha     D30 Trimshamsha
    D4  Chaturthamsha   D16 Shodashamsha     D40 Khavedamsha
    D7  Saptamsha       D20 Vimshamsha       D45 Akshavedamsha
                                             D60 Shashtiamsha

Each rule below is annotated with its classical (Parashari / Brihat Parashara
Hora Shastra) definition.

VERIFICATION STATUS — read this. Like the numeric engine, this module encodes
documented algorithms; it does NOT self-certify their output. There are genuine
inter-source convention differences for a few vargas (notably the starting signs
of D16/D20/D24/D40/D45, and the exact D60 mapping). Before any varga SIGN is
trusted in production it must be cross-checked against trusted Jyotish software
configured with the same conventions — exactly the stage-1 independent
verification the ephemeris fixtures require. We NEVER fabricate a reference and
NEVER treat "the code ran" as proof the rule is right. The rules with the
highest cross-source agreement (and dedicated spot-check tests) are D1, D2, D3,
D9, D10, D12, D30, D60.
"""
from __future__ import annotations

from typing import Callable, Dict, List, Tuple

from . import vedic_math as vm

SIGN_ARC = vm.SIGN_ARC  # 30.0

# --------------------------------------------------------------------------- #
# Sign-classification helpers (all take a 0-based sign index, 0=Aries..11=Pisces)
# --------------------------------------------------------------------------- #
def _is_odd_sign(s: int) -> bool:
    """Odd sign in the 1-based sense: Aries, Gemini, ... (0-based even index)."""
    return s % 2 == 0

def _is_movable(s: int) -> bool:   # chara / cardinal: Aries, Cancer, Libra, Capricorn
    return s % 3 == 0

def _is_fixed(s: int) -> bool:     # sthira: Taurus, Leo, Scorpio, Aquarius
    return s % 3 == 1

def _is_dual(s: int) -> bool:      # dwiswabhava: Gemini, Virgo, Sagittarius, Pisces
    return s % 3 == 2

def _element(s: int) -> int:
    """0 = fire (Aries…), 1 = earth (Taurus…), 2 = air (Gemini…), 3 = water (Cancer…)."""
    return s % 4


def _part(d: float, n: int) -> int:
    """Index (0..n-1) of the equal 1/n division of a sign that `d`° falls in."""
    p = int(d * n / SIGN_ARC)
    if p < 0:
        return 0
    if p >= n:
        return n - 1  # guard the d≈30 upper edge
    return p


def _split(longitude: float) -> Tuple[int, float]:
    """(0-based sign index, degrees within sign [0,30))."""
    lon = vm.normalize_longitude(longitude)
    s = int(lon // SIGN_ARC)
    return s, lon - s * SIGN_ARC


# --------------------------------------------------------------------------- #
# Per-varga sign rules.  Each fn maps (sign_index s, degrees_in_sign d) -> sign.
# --------------------------------------------------------------------------- #
def _d1(s: int, d: float) -> int:
    # Rashi: the sign itself.
    return s

def _d2_hora(s: int, d: float) -> int:
    # Hora (2 parts of 15°). Odd signs: 1st half Sun's Hora (Leo), 2nd Moon's
    # (Cancer). Even signs: reversed. Only ever Leo(4) or Cancer(3).
    first_half = d < 15.0
    if _is_odd_sign(s):
        return 4 if first_half else 3      # Leo, then Cancer
    return 3 if first_half else 4          # Cancer, then Leo

def _d3_drekkana(s: int, d: float) -> int:
    # Drekkana (3 parts of 10°): 1st→same, 2nd→5th sign, 3rd→9th sign.
    return (s + 4 * _part(d, 3)) % 12

def _d4_chaturthamsha(s: int, d: float) -> int:
    # Chaturthamsha (4 parts of 7°30'): the four kendras from the sign
    # (same, 4th, 7th, 10th).
    return (s + 3 * _part(d, 4)) % 12

def _d7_saptamsha(s: int, d: float) -> int:
    # Saptamsha (7 parts): odd signs start from the sign; even signs from the 7th.
    start = s if _is_odd_sign(s) else (s + 6) % 12
    return (start + _part(d, 7)) % 12

def _d9_navamsa(s: int, d: float) -> int:
    # Navamsa (9 parts of 3°20'). Start sign by modality: movable→same,
    # fixed→9th, dual→5th. (Equivalent to the element rule fire→Aries,
    # earth→Capricorn, air→Libra, water→Cancer, and to the continuous
    # floor(longitude / 3°20') mod 12.)
    if _is_movable(s):
        start = s
    elif _is_fixed(s):
        start = (s + 8) % 12
    else:
        start = (s + 4) % 12
    return (start + _part(d, 9)) % 12

def _d10_dashamsha(s: int, d: float) -> int:
    # Dashamsha (10 parts of 3°): odd signs start from the sign; even from the 9th.
    start = s if _is_odd_sign(s) else (s + 8) % 12
    return (start + _part(d, 10)) % 12

def _d12_dwadashamsha(s: int, d: float) -> int:
    # Dwadashamsha (12 parts of 2°30'): always start from the sign itself.
    return (s + _part(d, 12)) % 12

def _d16_shodashamsha(s: int, d: float) -> int:
    # Shodashamsha (16 parts): movable→Aries, fixed→Leo, dual→Sagittarius.
    if _is_movable(s):
        start = 0
    elif _is_fixed(s):
        start = 4
    else:
        start = 8
    return (start + _part(d, 16)) % 12

def _d20_vimshamsha(s: int, d: float) -> int:
    # Vimshamsha (20 parts): movable→Aries, fixed→Sagittarius, dual→Leo.
    if _is_movable(s):
        start = 0
    elif _is_fixed(s):
        start = 8
    else:
        start = 4
    return (start + _part(d, 20)) % 12

def _d24_chaturvimshamsha(s: int, d: float) -> int:
    # Chaturvimshamsha (24 parts): odd signs→Leo, even signs→Cancer.
    start = 4 if _is_odd_sign(s) else 3
    return (start + _part(d, 24)) % 12

def _d27_bhamsha(s: int, d: float) -> int:
    # Bhamsha / Nakshatramsha (27 parts): fire→Aries, earth→Cancer,
    # air→Libra, water→Capricorn.
    start = (0, 3, 6, 9)[_element(s)]
    return (start + _part(d, 27)) % 12

# D30 Trimshamsha — UNEQUAL divisions (5/5/8/7/5), fixed target signs.
# Odd signs, ascending degrees: Mars, Saturn, Jupiter, Mercury, Venus.
# Even signs (reversed): Venus, Mercury, Jupiter, Saturn, Mars.
_TRIMSHA_ODD = ((5.0, 0), (10.0, 10), (18.0, 8), (25.0, 2), (30.0, 6))
_TRIMSHA_EVEN = ((5.0, 1), (12.0, 5), (20.0, 11), (25.0, 9), (30.0, 7))

def _d30_trimshamsha(s: int, d: float) -> int:
    table = _TRIMSHA_ODD if _is_odd_sign(s) else _TRIMSHA_EVEN
    for upper, sign in table:
        if d < upper:
            return sign
    return table[-1][1]  # d≈30 upper edge

def _d40_khavedamsha(s: int, d: float) -> int:
    # Khavedamsha (40 parts): odd signs→Aries, even signs→Libra.
    start = 0 if _is_odd_sign(s) else 6
    return (start + _part(d, 40)) % 12

def _d45_akshavedamsha(s: int, d: float) -> int:
    # Akshavedamsha (45 parts): movable→Aries, fixed→Leo, dual→Sagittarius.
    if _is_movable(s):
        start = 0
    elif _is_fixed(s):
        start = 4
    else:
        start = 8
    return (start + _part(d, 45)) % 12

def _d60_shashtiamsha(s: int, d: float) -> int:
    # Shashtiamsha (60 parts of 0°30'): count floor(2 × degrees) signs from the
    # sign itself.
    return (s + int(d * 2.0)) % 12


# --------------------------------------------------------------------------- #
# Registry
# --------------------------------------------------------------------------- #
class VargaScheme:
    __slots__ = ("key", "name", "sanskrit", "divisions", "rule", "signifies")

    def __init__(self, key: str, name: str, sanskrit: str, divisions: int,
                 rule: Callable[[int, float], int], signifies: str):
        self.key = key
        self.name = name
        self.sanskrit = sanskrit
        self.divisions = divisions
        self.rule = rule
        self.signifies = signifies


# Order follows the classical Shodasavarga enumeration.
VARGA_SCHEMES: Dict[str, VargaScheme] = {v.key: v for v in (
    VargaScheme("D1",  "Rashi",            "Rashi",            1,  _d1,               "body, overall life"),
    VargaScheme("D2",  "Hora",             "Hora",             2,  _d2_hora,          "wealth, resources"),
    VargaScheme("D3",  "Drekkana",         "Drekkana",         3,  _d3_drekkana,      "siblings, courage"),
    VargaScheme("D4",  "Chaturthamsha",    "Chaturthamsha",    4,  _d4_chaturthamsha, "fortune, property, home"),
    VargaScheme("D7",  "Saptamsha",        "Saptamsha",        7,  _d7_saptamsha,     "children, progeny"),
    VargaScheme("D9",  "Navamsa",          "Navamsa",          9,  _d9_navamsa,       "spouse, dharma, overall strength"),
    VargaScheme("D10", "Dashamsha",        "Dashamsha",        10, _d10_dashamsha,    "career, profession, status"),
    VargaScheme("D12", "Dwadashamsha",     "Dwadashamsha",     12, _d12_dwadashamsha, "parents, ancestry"),
    VargaScheme("D16", "Shodashamsha",     "Shodashamsha",     16, _d16_shodashamsha, "vehicles, comforts, luxuries"),
    VargaScheme("D20", "Vimshamsha",       "Vimshamsha",       20, _d20_vimshamsha,   "spiritual practice, worship"),
    VargaScheme("D24", "Chaturvimshamsha", "Chaturvimshamsha", 24, _d24_chaturvimshamsha, "education, learning"),
    VargaScheme("D27", "Bhamsha",          "Bhamsha",          27, _d27_bhamsha,      "strengths and weaknesses"),
    VargaScheme("D30", "Trimshamsha",      "Trimshamsha",      30, _d30_trimshamsha,  "misfortunes, adversity"),
    VargaScheme("D40", "Khavedamsha",      "Khavedamsha",      40, _d40_khavedamsha,  "maternal legacy, auspiciousness"),
    VargaScheme("D45", "Akshavedamsha",    "Akshavedamsha",    45, _d45_akshavedamsha, "paternal legacy, character"),
    VargaScheme("D60", "Shashtiamsha",     "Shashtiamsha",     60, _d60_shashtiamsha, "overall, karmic/past-life"),
)}

SHODASAVARGA: List[str] = list(VARGA_SCHEMES.keys())


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def sign_info(index: int) -> Dict[str, object]:
    """Sign details for a 0-based sign index, matching vedic_math.rashi()'s keys
    (minus degree_in_sign, which is meaningless for a divisional sign)."""
    number, english, sanskrit, lord = vm.RASHIS[index % 12]
    return {"number": number, "name": english, "sanskrit": sanskrit, "lord": lord}


def divisional_sign_index(longitude: float, key: str) -> int:
    """0-based sign index of `longitude` in the varga identified by `key`."""
    scheme = VARGA_SCHEMES[key.upper()]
    s, d = _split(longitude)
    return scheme.rule(s, d) % 12


def divisional_placement(longitude: float, key: str) -> Dict[str, object]:
    """Full placement of `longitude` in one varga: the scheme + resulting sign."""
    scheme = VARGA_SCHEMES[key.upper()]
    idx = divisional_sign_index(longitude, key)
    return {
        "varga": scheme.key,
        "name": scheme.name,
        "divisions": scheme.divisions,
        "signifies": scheme.signifies,
        "sign": sign_info(idx),
    }


def all_divisional_signs(longitude: float) -> Dict[str, Dict[str, object]]:
    """Every Shodasavarga sign for a single longitude (key -> sign_info)."""
    return {key: sign_info(divisional_sign_index(longitude, key)) for key in SHODASAVARGA}


def divisional_chart(positions: Dict[str, float], key: str) -> Dict[str, Dict[str, object]]:
    """Map a {body_id: sidereal_longitude} dict into one varga.

    Returns {body_id: sign_info}. The caller (service/CLI) supplies positions
    taken from a real StructuredChart — this module never computes a longitude.
    """
    return {body: sign_info(divisional_sign_index(lon, key)) for body, lon in positions.items()}


def conventions() -> Dict[str, object]:
    """The varga rule-set identity — stored with results so they are reproducible
    and their verification status is never lost."""
    return {
        "system": "shodasavarga",
        "tradition": "parashari",
        "count": len(SHODASAVARGA),
        "vargas": [
            {"key": v.key, "name": v.name, "divisions": v.divisions, "signifies": v.signifies}
            for v in VARGA_SCHEMES.values()
        ],
        "verification": "sign outputs require stage-1 independent cross-check "
                        "against trusted Jyotish software before production trust",
    }
