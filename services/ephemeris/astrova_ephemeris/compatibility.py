"""
Ashtakoota (Guna Milan) compatibility engine.

This module computes the traditional 36-point compatibility score based on the
Moon's nakshatra and rashi of two charts. It performs purely deterministic
Vedic mathematical derivation without any interpretation.

The 8 Kootas:
1. Varna (1 point): Work/Caste compatibility (based on Moon sign).
2. Vashya (2 points): Dominance/Attraction (based on Moon sign).
3. Tara (3 points): Destiny/Star distance (based on Nakshatra).
4. Yoni (4 points): Physical compatibility (based on Nakshatra).
5. Graha Maitri (5 points): Planetary friendship (based on Moon sign lords).
6. Gana (6 points): Temperament (based on Nakshatra).
7. Bhakoot (7 points): Rashi distance (based on Moon sign).
8. Nadi (8 points): Health/Genes (based on Nakshatra).
"""

from __future__ import annotations
from typing import Dict, Any

from . import vedic_math as vm
from . import dignities


def get_varna(sign_num: int) -> int:
    """Returns a numerical value for Varna.
    Brahmin=4, Kshatriya=3, Vaishya=2, Shudra=1.
    sign_num is 1-based (1=Aries ... 12=Pisces).
    """
    idx = (sign_num - 1) % 4
    # 0 (Aries) -> Kshatriya (3)
    # 1 (Taurus) -> Vaishya (2)
    # 2 (Gemini) -> Shudra (1)
    # 3 (Cancer) -> Brahmin (4)
    return {0: 3, 1: 2, 2: 1, 3: 4}[idx]


def get_vashya(sign_num: int, degree_in_sign: float) -> str:
    """Returns Vashya category: manava, chatushpada, jalachara, vanachara, keeta."""
    s = sign_num
    if s in (1, 2): return "chatushpada"
    if s in (3, 6, 7, 11): return "manava"
    if s in (4, 12): return "jalachara"
    if s == 5: return "vanachara"
    if s == 8: return "keeta"
    if s == 9: # Sagittarius
        return "manava" if degree_in_sign < 15.0 else "chatushpada"
    if s == 10: # Capricorn
        return "chatushpada" if degree_in_sign < 15.0 else "jalachara"
    return "manava" # unreachable


def get_yoni(nak_num: int) -> str:
    """Returns the Yoni animal for a 1-based nakshatra."""
    animals = {
        1: "horse", 2: "elephant", 3: "sheep", 4: "serpent", 5: "serpent",
        6: "dog", 7: "cat", 8: "sheep", 9: "cat", 10: "rat", 11: "rat",
        12: "cow", 13: "buffalo", 14: "tiger", 15: "buffalo", 16: "tiger",
        17: "deer", 18: "deer", 19: "dog", 20: "monkey", 21: "mongoose",
        22: "monkey", 23: "lion", 24: "horse", 25: "lion", 26: "cow", 27: "elephant"
    }
    return animals[nak_num]


def get_gana(nak_num: int) -> str:
    """Returns the Gana for a 1-based nakshatra: deva, manushya, rakshasa."""
    deva = {1, 5, 7, 8, 13, 15, 17, 22, 27}
    manushya = {2, 4, 6, 11, 12, 20, 21, 25, 26}
    # rakshasa = {3, 9, 10, 14, 16, 18, 19, 23, 24}
    if nak_num in deva: return "deva"
    if nak_num in manushya: return "manushya"
    return "rakshasa"


def get_nadi(nak_num: int) -> str:
    """Returns the Nadi for a 1-based nakshatra: adi, madhya, antya."""
    adi = {1, 6, 7, 12, 13, 18, 19, 24, 25}
    madhya = {2, 5, 8, 11, 14, 17, 20, 23, 26}
    # antya = {3, 4, 9, 10, 15, 16, 21, 22, 27}
    if nak_num in adi: return "adi"
    if nak_num in madhya: return "madhya"
    return "antya"


def varna_koota(boy_sign: int, girl_sign: int) -> Dict[str, Any]:
    bv = get_varna(boy_sign)
    gv = get_varna(girl_sign)
    score = 1.0 if bv >= gv else 0.0
    # Special exception: if same sign lord, it's considered compatible (1 point).
    # We stick to pure caste points here.
    return {"koota": "varna", "max_points": 1, "score": score, "boy_varna": bv, "girl_varna": gv}


def vashya_koota(boy_vashya: str, girl_vashya: str) -> Dict[str, Any]:
    # M: manava, C: chatushpada, J: jalachara, V: vanachara, K: keeta
    # M-M:2, M-C:0.5, M-J:0.5, M-V:0, M-K:1
    # C-M:0.5, C-C:2, C-J:1, C-V:0, C-K:1
    # J-M:0.5, J-C:1, J-J:2, J-V:0, J-K:1
    # V-M:0, V-C:0, V-J:0, V-V:2, V-K:0
    # K-M:1, K-C:1, K-J:1, K-V:0, K-K:2
    mat = {
        ("manava", "manava"): 2.0, ("manava", "chatushpada"): 0.5, ("manava", "jalachara"): 0.5, ("manava", "vanachara"): 0.0, ("manava", "keeta"): 1.0,
        ("chatushpada", "manava"): 0.5, ("chatushpada", "chatushpada"): 2.0, ("chatushpada", "jalachara"): 1.0, ("chatushpada", "vanachara"): 0.0, ("chatushpada", "keeta"): 1.0,
        ("jalachara", "manava"): 0.5, ("jalachara", "chatushpada"): 1.0, ("jalachara", "jalachara"): 2.0, ("jalachara", "vanachara"): 0.0, ("jalachara", "keeta"): 1.0,
        ("vanachara", "manava"): 0.0, ("vanachara", "chatushpada"): 0.0, ("vanachara", "jalachara"): 0.0, ("vanachara", "vanachara"): 2.0, ("vanachara", "keeta"): 0.0,
        ("keeta", "manava"): 1.0, ("keeta", "chatushpada"): 1.0, ("keeta", "jalachara"): 1.0, ("keeta", "vanachara"): 0.0, ("keeta", "keeta"): 2.0,
    }
    score = mat.get((boy_vashya, girl_vashya), 0.0)
    return {"koota": "vashya", "max_points": 2, "score": score, "boy_vashya": boy_vashya, "girl_vashya": girl_vashya}


def tara_koota(boy_nak: int, girl_nak: int) -> Dict[str, Any]:
    # Girl to Boy
    dist_gb = ((boy_nak - girl_nak) % 27) + 1
    r1 = dist_gb % 9
    r1 = 9 if r1 == 0 else r1
    # 3, 5, 7 are bad
    s1 = 0.0 if r1 in (3, 5, 7) else 1.5

    # Boy to Girl
    dist_bg = ((girl_nak - boy_nak) % 27) + 1
    r2 = dist_bg % 9
    r2 = 9 if r2 == 0 else r2
    s2 = 0.0 if r2 in (3, 5, 7) else 1.5

    return {"koota": "tara", "max_points": 3, "score": s1 + s2, "girl_to_boy_score": s1, "boy_to_girl_score": s2}


def yoni_koota(boy_yoni: str, girl_yoni: str) -> Dict[str, Any]:
    if boy_yoni == girl_yoni:
        score = 4.0
    else:
        hostile_pairs = {
            frozenset({"horse", "buffalo"}), frozenset({"elephant", "lion"}), frozenset({"sheep", "monkey"}),
            frozenset({"serpent", "mongoose"}), frozenset({"dog", "deer"}), frozenset({"cat", "rat"}), frozenset({"cow", "tiger"})
        }
        if frozenset({boy_yoni, girl_yoni}) in hostile_pairs:
            score = 0.0
        else:
            # Default to neutral for unmatched pairs in this simple baseline.
            # In complete system, friendly/neutral/enemy maps are elaborate.
            # 2.0 is neutral.
            score = 2.0

    return {"koota": "yoni", "max_points": 4, "score": score, "boy_yoni": boy_yoni, "girl_yoni": girl_yoni}


def graha_maitri_koota(boy_lord: str, girl_lord: str) -> Dict[str, Any]:
    if boy_lord == girl_lord:
        score = 5.0
    else:
        b_rel = dignities.naisargika_relation(boy_lord, girl_lord)
        g_rel = dignities.naisargika_relation(girl_lord, boy_lord)
        
        def val(rel):
            return {"friend": 1, "neutral": 0, "enemy": -1}[rel]
        
        sum_val = val(b_rel) + val(g_rel)
        if sum_val == 2: score = 5.0
        elif sum_val == 1: score = 4.0
        elif sum_val == 0:
            if b_rel == "neutral" and g_rel == "neutral": score = 3.0
            else: score = 1.0 # friend/enemy
        elif sum_val == -1: score = 0.5
        else: score = 0.0 # -2
        
    return {"koota": "graha_maitri", "max_points": 5, "score": score, "boy_lord": boy_lord, "girl_lord": girl_lord}


def gana_koota(boy_gana: str, girl_gana: str) -> Dict[str, Any]:
    mat = {
        ("deva", "deva"): 6.0, ("deva", "manushya"): 6.0, ("deva", "rakshasa"): 1.0,
        ("manushya", "deva"): 5.0, ("manushya", "manushya"): 6.0, ("manushya", "rakshasa"): 0.0,
        ("rakshasa", "deva"): 0.0, ("rakshasa", "manushya"): 0.0, ("rakshasa", "rakshasa"): 6.0,
    }
    score = mat.get((boy_gana, girl_gana), 0.0)
    return {"koota": "gana", "max_points": 6, "score": score, "boy_gana": boy_gana, "girl_gana": girl_gana}


def bhakoot_koota(boy_sign: int, girl_sign: int) -> Dict[str, Any]:
    dist = ((boy_sign - girl_sign) % 12) + 1
    # Good: 1, 7, 3, 11, 4, 10
    # Bad: 2, 12, 5, 9, 6, 8
    score = 7.0 if dist in (1, 3, 4, 7, 10, 11) else 0.0
    return {"koota": "bhakoot", "max_points": 7, "score": score, "boy_sign": boy_sign, "girl_sign": girl_sign, "distance": dist}


def nadi_koota(boy_nadi: str, girl_nadi: str) -> Dict[str, Any]:
    score = 0.0 if boy_nadi == girl_nadi else 8.0
    return {"koota": "nadi", "max_points": 8, "score": score, "boy_nadi": boy_nadi, "girl_nadi": girl_nadi}


def calculate_ashtakoota(boy_moon_lon: float, girl_moon_lon: float) -> Dict[str, Any]:
    """Calculates all 8 kootas from the sidereal Moon longitudes."""
    b_nak = vm.nakshatra(boy_moon_lon)
    b_sign = vm.rashi(boy_moon_lon)
    g_nak = vm.nakshatra(girl_moon_lon)
    g_sign = vm.rashi(girl_moon_lon)

    boy_n_num = int(b_nak["number"])
    girl_n_num = int(g_nak["number"])
    boy_s_num = int(b_sign["number"])
    girl_s_num = int(g_sign["number"])
    
    boy_vashya = get_vashya(boy_s_num, float(b_sign["degree_in_sign"]))
    girl_vashya = get_vashya(girl_s_num, float(g_sign["degree_in_sign"]))

    boy_lord = str(b_sign["lord"])
    girl_lord = str(g_sign["lord"])

    kootas = [
        varna_koota(boy_s_num, girl_s_num),
        vashya_koota(boy_vashya, girl_vashya),
        tara_koota(boy_n_num, girl_n_num),
        yoni_koota(get_yoni(boy_n_num), get_yoni(girl_n_num)),
        graha_maitri_koota(boy_lord, girl_lord),
        gana_koota(get_gana(boy_n_num), get_gana(girl_n_num)),
        bhakoot_koota(boy_s_num, girl_s_num),
        nadi_koota(get_nadi(boy_n_num), get_nadi(girl_n_num))
    ]

    total_score = sum(k["score"] for k in kootas)
    max_score = 36.0

    return {
        "total_score": total_score,
        "max_score": max_score,
        "kootas": kootas,
        "boy_moon": {"sign": boy_s_num, "nakshatra": boy_n_num},
        "girl_moon": {"sign": girl_s_num, "nakshatra": girl_n_num},
        "conventions": {
            "system": "ashtakoota",
            "scope": "8-koota matching based on Moon positions",
            "verification": "Standard values implemented; Yoni neutral matching simplified; expert review required before production trust."
        }
    }
