"""
Graha drishti (planetary aspects) — pure, deterministic sign/house geometry.

In Parashari (Vedic) astrology a planet *aspects* (drishti, "gaze") the sign it
sits in reckoned outward, casting influence on other whole signs. Unlike Western
degree-and-orb aspects, classical graha drishti is **whole-sign based**: a planet
aspects an entire sign (and therefore every body in it) — so this reduces to
integer arithmetic on 0-based sign indices, with no astronomy and no Swiss
Ephemeris dependency (fully offline-testable, like vedic_math / dasha / vargas).

Rules encoded here (counting is INCLUSIVE — the planet's own sign is the 1st):

    * Every graha casts a FULL aspect on the 7th sign from itself (offset +6).
    * Special extra aspects (in addition to the 7th):
          Mars     — 4th and 8th        (offsets +3, +7)
          Jupiter  — 5th and 9th        (offsets +4, +8)
          Saturn   — 3rd and 10th       (offsets +2, +9)

These special aspects are **undisputed** classical Parashari rules (Brihat
Parashara Hora Shastra) and are asserted at import so an accidental edit can
never silently change them.

VERIFICATION STATUS — read this.
    * The luminaries/benefics/malefics full 7th aspect and the Mars/Jupiter/
      Saturn special aspects are universally agreed and safe.
    * **Rahu/Ketu (the nodes) are the one genuinely disputed case.** Sources
      variously give the nodes no graha drishti, only the 7th, or a Jupiter-like
      5th/7th/9th. We do NOT silently pick a side: the node convention is an
      explicit parameter (`node_aspects=`), it travels with every result via
      `conventions()`, and it is flagged for expert review. The conservative
      default is `"seventh_only"` (the universally-agreed aspect only).
    * This module computes WHOLE-SIGN graha drishti only. Degree-based
      drishti-bala (the Sripati "virupa" aspect *strengths*) is a separate
      strength calculation that belongs to a later Shadbala module, not here.
    * As everywhere in Astrova: documented algorithms, never LLM-derived, and
      the interpretation of an aspect ("what it means") is NOT this module's job.
"""
from __future__ import annotations

from typing import Dict, FrozenSet, List, Tuple

from . import vedic_math as vm

# --------------------------------------------------------------------------- #
# The nine grahas. Only these cast graha drishti; anything else (e.g. the
# ascendant, a special point) casts nothing but may still be *aspected*.
# --------------------------------------------------------------------------- #
GRAHAS: Tuple[str, ...] = (
    "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu",
)
NODES: Tuple[str, ...] = ("rahu", "ketu")

# Inclusive-count sign offsets (Nth sign from a planet -> offset N-1).
FULL_ASPECT_OFFSET = 6                       # the 7th sign — cast by EVERY graha

SPECIAL_ASPECT_OFFSETS: Dict[str, Tuple[int, ...]] = {
    "mars": (3, 7),        # 4th and 8th
    "jupiter": (4, 8),     # 5th and 9th
    "saturn": (2, 9),      # 3rd and 10th
}

# Node graha-drishti is disputed. Each option lists the EXTRA offsets beyond the
# universal 7th; `None` means the nodes cast no graha drishti at all.
NODE_ASPECT_EXTRA: Dict[str, "Tuple[int, ...] | None"] = {
    "seventh_only": (),                # only the 7th (conservative default)
    "five_seven_nine": (4, 8),         # + 5th and 9th (Jupiter-like; common in modern software)
    "none": None,                      # nodes cast nothing
}
DEFAULT_NODE_ASPECTS = "seventh_only"

# --- integrity anchors: the undisputed classical rules, asserted at import --- #
assert FULL_ASPECT_OFFSET == 6                        # 7th sign
assert SPECIAL_ASPECT_OFFSETS["mars"] == (3, 7)       # 4th, 8th
assert SPECIAL_ASPECT_OFFSETS["jupiter"] == (4, 8)    # 5th, 9th
assert SPECIAL_ASPECT_OFFSETS["saturn"] == (2, 9)     # 3rd, 10th


# --------------------------------------------------------------------------- #
# Core offset / geometry helpers
# --------------------------------------------------------------------------- #
def nth_from_offset(offset: int) -> int:
    """The classical 'Nth sign/house' for a 0-based sign offset (inclusive)."""
    return (offset % 12) + 1


def aspect_offsets(body_id: str, *, node_aspects: str = DEFAULT_NODE_ASPECTS) -> FrozenSet[int]:
    """The set of 0-based sign offsets `body_id` casts a graha drishti onto.

    Returns an EMPTY set for any id that is not one of the nine grahas (so the
    ascendant, house cusps, etc. correctly cast nothing while still being valid
    aspect *targets*). `node_aspects` selects the disputed Rahu/Ketu convention.
    """
    bid = body_id.lower()
    if bid not in GRAHAS:
        return frozenset()
    if bid in NODES:
        extra = NODE_ASPECT_EXTRA[node_aspects]
        if extra is None:
            return frozenset()
        return frozenset((FULL_ASPECT_OFFSET,) + extra)
    return frozenset((FULL_ASPECT_OFFSET,) + SPECIAL_ASPECT_OFFSETS.get(bid, ()))


def signs_aspected_by(body_id: str, sign_index: int, *,
                      node_aspects: str = DEFAULT_NODE_ASPECTS) -> FrozenSet[int]:
    """0-based sign indices aspected by `body_id` sitting in `sign_index`."""
    s = sign_index % 12
    return frozenset((s + off) % 12 for off in aspect_offsets(body_id, node_aspects=node_aspects))


def signs_aspected_by_longitude(body_id: str, longitude: float, *,
                                node_aspects: str = DEFAULT_NODE_ASPECTS) -> FrozenSet[int]:
    """Convenience: like `signs_aspected_by` but from a sidereal longitude.

    The longitude is only used to find the whole sign — graha drishti does not
    depend on the degree within the sign.
    """
    return signs_aspected_by(body_id, vm.sign_index(longitude), node_aspects=node_aspects)


def casts_aspect(body_id: str, body_sign: int, target_sign: int, *,
                 node_aspects: str = DEFAULT_NODE_ASPECTS) -> bool:
    """Does `body_id` (in `body_sign`) aspect `target_sign`? (whole-sign)."""
    return (target_sign % 12) in signs_aspected_by(body_id, body_sign, node_aspects=node_aspects)


def houses_aspected_by(body_id: str, body_sign: int, ascendant_sign: int, *,
                       node_aspects: str = DEFAULT_NODE_ASPECTS) -> FrozenSet[int]:
    """Whole-sign HOUSE numbers (1..12, relative to the ascendant) that `body_id`
    aspects from `body_sign`."""
    asc = ascendant_sign % 12
    return frozenset(
        ((sign - asc) % 12) + 1
        for sign in signs_aspected_by(body_id, body_sign, node_aspects=node_aspects)
    )


# --------------------------------------------------------------------------- #
# Whole-chart aspect graph
# --------------------------------------------------------------------------- #
def aspects_between(sign_by_body: Dict[str, int], *,
                    node_aspects: str = DEFAULT_NODE_ASPECTS) -> List[Dict[str, object]]:
    """Directed graha-drishti edges among the bodies in `sign_by_body`.

    `sign_by_body` maps a body id -> its 0-based sign index. Non-graha ids (e.g.
    "ascendant") are valid *targets* but cast nothing. Graha drishti is generally
    ASYMMETRIC (Saturn's 10th aspect is one-way); a mutual 7th aspect shows up as
    two reciprocal rows.

    Returns a list (sorted for determinism) of
        {"from": id, "to": id, "nth": 1..12, "special": bool}
    where `nth` is the classical aspect (7 = the full 7th aspect) and `special`
    marks the Mars/Jupiter/Saturn (or node 5th/9th) extra aspects.
    """
    rows: List[Dict[str, object]] = []
    items = list(sign_by_body.items())
    for a_id, a_sign in items:
        offs = aspect_offsets(a_id, node_aspects=node_aspects)
        if not offs:
            continue
        for b_id, b_sign in items:
            if a_id == b_id:
                continue
            off = (int(b_sign) - int(a_sign)) % 12
            if off in offs:
                rows.append({
                    "from": a_id,
                    "to": b_id,
                    "nth": off + 1,
                    "special": off != FULL_ASPECT_OFFSET,
                })
    rows.sort(key=lambda r: (r["from"], r["to"]))
    return rows


def bodies_aspecting_sign(sign_by_body: Dict[str, int], target_sign: int, *,
                          node_aspects: str = DEFAULT_NODE_ASPECTS) -> List[str]:
    """Which bodies in `sign_by_body` aspect `target_sign` (sorted)."""
    t = target_sign % 12
    return sorted(
        bid for bid, s in sign_by_body.items()
        if casts_aspect(bid, s, t, node_aspects=node_aspects)
    )


def mutual_aspects(sign_by_body: Dict[str, int], *,
                   node_aspects: str = DEFAULT_NODE_ASPECTS) -> List[Tuple[str, str]]:
    """Unordered pairs that aspect each other (each pair once, sorted)."""
    edges = {(r["from"], r["to"]) for r in aspects_between(sign_by_body, node_aspects=node_aspects)}
    pairs = {tuple(sorted((a, b))) for (a, b) in edges if (b, a) in edges}
    return sorted(pairs)


def conventions(*, node_aspects: str = DEFAULT_NODE_ASPECTS) -> Dict[str, object]:
    """The graha-drishti rule-set identity — stored with results so they are
    reproducible and their verification status is never lost."""
    if node_aspects not in NODE_ASPECT_EXTRA:
        raise KeyError(
            f"unknown node_aspects {node_aspects!r}; "
            f"expected one of {sorted(NODE_ASPECT_EXTRA)}"
        )
    node_nth = sorted(nth_from_offset(o) for o in aspect_offsets("rahu", node_aspects=node_aspects))
    return {
        "system": "parashari_graha_drishti",
        "counting": "whole-sign, inclusive (the planet's own sign is the 1st; 7th sign = offset 6)",
        "full_aspect": "every graha aspects the 7th sign from itself",
        "special_aspects": {
            "mars": "4th and 8th",
            "jupiter": "5th and 9th",
            "saturn": "3rd and 10th",
        },
        "nodes": {
            "convention": node_aspects,
            "aspects_nth": node_nth or "none",
            "options": sorted(NODE_ASPECT_EXTRA),
            "note": "Rahu/Ketu graha drishti is disputed across sources. Default "
                    "is the conservative 7th-only; select 'five_seven_nine' or "
                    "'none' explicitly. Flagged for expert review.",
        },
        "scope": "whole-sign graha drishti only — degree-based drishti-bala "
                 "(virupa strengths) is a separate Shadbala module, not computed here",
        "verification": "Mars/Jupiter/Saturn special aspects and the universal 7th "
                        "aspect are undisputed classical Parashari rules; the nodal "
                        "aspect convention requires expert confirmation before "
                        "production trust. Interpretation is out of scope.",
    }
