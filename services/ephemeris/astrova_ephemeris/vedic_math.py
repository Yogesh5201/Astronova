"""
Pure Vedic *derivations* from a sidereal ecliptic longitude.

These are deterministic ARITHMETIC transforms of an angle (sign, nakshatra,
pada) — NOT astronomy and NOT interpretation. They contain no Swiss Ephemeris
dependency and are fully unit-tested offline (see tests/test_vedic_math.py).

Interpretation (what a placement "means") lives in a separate layer and is the
job of the reviewed rule engine + AI, never this module.
"""

from __future__ import annotations

from typing import Dict

# 27 nakshatras span 360° -> each is 13°20'. 108 padas span 360° -> each 3°20'.
NAKSHATRA_ARC = 360.0 / 27.0   # 13.3333...°
PADA_ARC = 360.0 / 108.0       # 3.3333...°
SIGN_ARC = 30.0

# --- 12 Rashis (signs) ------------------------------------------------------
# (number, English, Sanskrit, ruling planet)
RASHIS = (
    (1, "Aries", "Mesha", "mars"),
    (2, "Taurus", "Vrishabha", "venus"),
    (3, "Gemini", "Mithuna", "mercury"),
    (4, "Cancer", "Karka", "moon"),
    (5, "Leo", "Simha", "sun"),
    (6, "Virgo", "Kanya", "mercury"),
    (7, "Libra", "Tula", "venus"),
    (8, "Scorpio", "Vrishchika", "mars"),
    (9, "Sagittarius", "Dhanu", "jupiter"),
    (10, "Capricorn", "Makara", "saturn"),
    (11, "Aquarius", "Kumbha", "saturn"),
    (12, "Pisces", "Meena", "jupiter"),
)

# --- 27 Nakshatras ----------------------------------------------------------
# (number, name, Vimshottari lord, deity, symbol)
# The lord cycle (Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury)
# repeats three times — this same order drives Vimshottari dasha.
NAKSHATRAS = (
    (1, "Ashwini", "ketu", "Ashwini Kumaras", "Horse's head"),
    (2, "Bharani", "venus", "Yama", "Yoni"),
    (3, "Krittika", "sun", "Agni", "Razor / flame"),
    (4, "Rohini", "moon", "Brahma (Prajapati)", "Ox cart / chariot"),
    (5, "Mrigashira", "mars", "Soma (Chandra)", "Deer's head"),
    (6, "Ardra", "rahu", "Rudra", "Teardrop / diamond"),
    (7, "Punarvasu", "jupiter", "Aditi", "Bow and quiver"),
    (8, "Pushya", "saturn", "Brihaspati", "Cow's udder / lotus"),
    (9, "Ashlesha", "mercury", "Nagas (Sarpa)", "Coiled serpent"),
    (10, "Magha", "ketu", "Pitris", "Royal throne"),
    (11, "Purva Phalguni", "venus", "Bhaga", "Front legs of a bed"),
    (12, "Uttara Phalguni", "sun", "Aryaman", "Back legs of a bed"),
    (13, "Hasta", "moon", "Savitr (Surya)", "Hand / fist"),
    (14, "Chitra", "mars", "Tvashtar (Vishwakarma)", "Bright jewel / pearl"),
    (15, "Swati", "rahu", "Vayu", "Young sprout / coral"),
    (16, "Vishakha", "jupiter", "Indra-Agni", "Triumphal archway"),
    (17, "Anuradha", "saturn", "Mitra", "Lotus / staff"),
    (18, "Jyeshtha", "mercury", "Indra", "Earring / umbrella"),
    (19, "Mula", "ketu", "Nirriti", "Bunch of roots"),
    (20, "Purva Ashadha", "venus", "Apas (Waters)", "Fan / winnowing basket"),
    (21, "Uttara Ashadha", "sun", "Vishvedevas", "Elephant tusk"),
    (22, "Shravana", "moon", "Vishnu", "Ear / three footprints"),
    (23, "Dhanishta", "mars", "Vasus", "Drum / flute"),
    (24, "Shatabhisha", "rahu", "Varuna", "Empty circle / 100 flowers"),
    (25, "Purva Bhadrapada", "jupiter", "Aja Ekapada", "Front of a funeral cot"),
    (26, "Uttara Bhadrapada", "saturn", "Ahir Budhnya", "Back of a funeral cot"),
    (27, "Revati", "mercury", "Pushan", "Fish / drum"),
)


def normalize_longitude(lon: float) -> float:
    """Wrap any real angle into [0, 360)."""
    return lon % 360.0


def sign_index(lon: float) -> int:
    """0-based sign index (0 = Aries ... 11 = Pisces)."""
    return int(normalize_longitude(lon) // SIGN_ARC)


def rashi(lon: float) -> Dict[str, object]:
    """Full sign placement for a sidereal longitude."""
    lon = normalize_longitude(lon)
    idx = sign_index(lon)
    number, english, sanskrit, lord = RASHIS[idx]
    return {
        "number": number,
        "name": english,
        "sanskrit": sanskrit,
        "lord": lord,
        "degree_in_sign": round(lon - idx * SIGN_ARC, 6),
    }


def nakshatra_index(lon: float) -> int:
    """0-based nakshatra index (0 = Ashwini ... 26 = Revati)."""
    return int(normalize_longitude(lon) // NAKSHATRA_ARC)


def pada(lon: float) -> int:
    """Pada within the nakshatra, 1..4."""
    lon = normalize_longitude(lon)
    global_pada = int(lon // PADA_ARC)      # 0..107
    return (global_pada % 4) + 1


def nakshatra(lon: float) -> Dict[str, object]:
    """Full nakshatra placement (name, lord, deity, symbol, pada)."""
    lon = normalize_longitude(lon)
    idx = nakshatra_index(lon)
    number, name, lord, deity, symbol = NAKSHATRAS[idx]
    return {
        "number": number,
        "name": name,
        "lord": lord,
        "deity": deity,
        "symbol": symbol,
        "pada": pada(lon),
        "degree_in_nakshatra": round(lon - idx * NAKSHATRA_ARC, 6),
    }
