"""
Composite natal report — PURE composition of the deterministic engines.

This layer answers "give me the whole deterministic picture of one chart" by
COLLECTING the outputs of the already-built, separately-verified engines
(divisional charts, aspects, dignities, ashtakavarga, shadbala, yogas, and —
with a transit chart — gochara) into a single structured document. It is the
input contract the reviewed rule engine and the AI interpretation layer (Phase
4) will consume.

INTEGRITY POSTURE
-----------------
* This module introduces **no new astronomical data and no interpretation**. The
  orchestration (which lives in `service.full_report`) calls `calculate_chart`
  (the Swiss Ephemeris pipeline) and the pure derived engines; everything here
  is pure dict manipulation over what those engines already produced.
* Each engine keeps its OWN verification status. `aggregate_verification`
  collects those statuses verbatim so the composite honestly surfaces which
  pieces are asserted-at-import, which remain PENDING stage-1 independent
  cross-check, and which are DEFERRED — the report never launders a
  convention-flagged section into looking settled.
* `build_highlights` only restates facts already computed by a section (or
  present on the chart); it makes no claim of its own.

Nothing here is self-certified and nothing is LLM-derived.
"""
from __future__ import annotations

from typing import Dict, List, Optional

REPORT_VERSION = 1

# The derived sections a full report can carry, in a stable presentation order.
# "gochara" is last because it is the only one that needs a second (transit)
# chart; it is omitted unless one is supplied.
DERIVED_SECTIONS = (
    "vargas",
    "aspects",
    "dignities",
    "ashtakavarga",
    "shadbala",
    "yogas",
    "gochara",
)

# Import-time asserts: the section list must be unique and non-empty so a typo
# can't silently drop or double a layer.
assert DERIVED_SECTIONS, "DERIVED_SECTIONS must be non-empty"
assert len(set(DERIVED_SECTIONS)) == len(DERIVED_SECTIONS), "duplicate section key"


def conventions() -> Dict[str, object]:
    """Machine-readable description of what a composite report is (and isn't)."""
    return {
        "system": "astrova_composite_report",
        "report_version": REPORT_VERSION,
        "scope": (
            "a COMPOSITION of the deterministic engines over a single natal chart "
            "(plus an optional transit chart for gochara); adds NO astronomical "
            "data and NO interpretation. Every section is produced by an already-"
            "built, separately-verified engine. What the combined picture MEANS "
            "for a person belongs to the reviewed rule/AI layer, not here."
        ),
        "sections": list(DERIVED_SECTIONS),
        "verification": (
            "This layer makes no new claims: it calls calculate_chart (the Swiss "
            "Ephemeris pipeline) and the pure derived engines, then collects their "
            "outputs and their OWN verification status verbatim. See each section's "
            "conventions() and the aggregated 'verification' block for which pieces "
            "are asserted-at-import vs pending stage-1 independent cross-check vs "
            "deferred. A section that cannot be computed for a given chart is "
            "reported as {'available': false, 'reason': ...}, never fabricated."
        ),
    }


# Phrases the engines use to flag a convention that is NOT yet independently
# verified / production-trusted. Different engines word this differently
# ("stage-1 cross-check" vs "expert confirmation before production trust"), so
# the composite must recognize ALL of them — under-detecting here would launder
# a flagged section into looking settled, which the integrity rules forbid.
_PENDING_MARKERS = (
    "stage-1",
    "expert confirmation",
    "expert review",
    "before production trust",
    "requires expert",
    "pending",
)


def section_integrity(section: str, conv: object) -> Dict[str, object]:
    """Normalize one engine's `conventions()` into a compact integrity summary.

    A section is flagged `pending_stage1_crosscheck` when its `verification`
    prose contains any known "not-yet-production-trusted" phrasing (see
    `_PENDING_MARKERS`) OR it exposes a non-empty `convention_flagged` list. The
    full `verification` string and any structured `undisputed_asserted` /
    `convention_flagged` / `deferred` lists are passed through verbatim so the
    composite discloses WHY a section is pending rather than hiding it behind a
    bare boolean. Defensive: engines expose slightly different shapes, so only
    the fields that are present are surfaced."""
    if not isinstance(conv, dict):
        return {"section": section, "system": None,
                "pending_stage1_crosscheck": False}
    verification = conv.get("verification")
    vtext = str(verification).lower() if verification else ""
    marker_hit = any(m in vtext for m in _PENDING_MARKERS)
    conv_flagged = conv.get("convention_flagged")
    pending = bool(marker_hit or conv_flagged)
    entry: Dict[str, object] = {
        "section": section,
        "system": conv.get("system"),
        "pending_stage1_crosscheck": pending,
    }
    if verification is not None:
        entry["verification"] = verification
    for k in ("undisputed_asserted", "convention_flagged", "deferred"):
        if k in conv:
            entry[k] = conv[k]
    return entry


def aggregate_verification(section_conventions: Dict[str, object]) -> Dict[str, object]:
    """Collect the per-section integrity statuses into one honest block.

    `section_conventions` maps section key -> that section's `conventions()`
    dict. Returns the flat list of sections needing stage-1 cross-check, the
    flattened list of deferred (never-fabricated) items, and the per-section
    detail."""
    per_section = [section_integrity(k, c) for k, c in section_conventions.items()]
    pending = sorted(e["section"] for e in per_section
                     if e.get("pending_stage1_crosscheck"))
    deferred: List[Dict[str, object]] = []
    for e in per_section:
        for d in (e.get("deferred") or []):
            name = d.get("name") if isinstance(d, dict) else str(d)
            reason = d.get("reason") if isinstance(d, dict) else None
            deferred.append({"section": e["section"], "name": name,
                             "reason": reason})
    return {
        "note": (
            "composite of already-verified deterministic layers; this report adds "
            "no new astronomical claims. Sections under 'pending_stage1_crosscheck' "
            "carry convention-flagged rules that must be independently cross-checked "
            "against trusted Jyotish software before production trust; items under "
            "'deferred' are deliberately not computed (never fabricated)."
        ),
        "pending_stage1_crosscheck": pending,
        "deferred": deferred,
        "per_section": per_section,
    }


def _get(d: object, *path):
    """Safe nested lookup: _get(obj, 'a', 'b') -> obj['a']['b'] or None."""
    cur = d
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return None
        cur = cur[key]
    return cur


def build_highlights(chart: Dict[str, object], sections: Dict[str, object]) -> List[str]:
    """A compact, factual scan of the chart — every line RESTATES something
    already computed (chart placements or a derived section), never a new claim.

    Pure: operates on the chart dict (`StructuredChart.to_dict()`) and the
    composed `sections` dict; each lookup is guarded so partial data degrades to
    fewer lines rather than an error."""
    hi: List[str] = []

    asc_sign = _get(chart, "ascendant", "sign", "name")
    if asc_sign:
        hi.append(f"Lagna (Ascendant): {asc_sign}")

    planets = {p.get("body_id"): p for p in (chart.get("planets") or [])
               if isinstance(p, dict)}

    moon = planets.get("moon")
    if isinstance(moon, dict):
        parts = []
        s = _get(moon, "sign", "name")
        if s:
            parts.append(s)
        nk = _get(moon, "nakshatra", "name")
        if nk:
            pada = _get(moon, "nakshatra", "pada")
            parts.append(f"{nk} nakshatra" + (f" pada {pada}" if pada else ""))
        if parts:
            hi.append("Moon: " + ", ".join(parts))

    sun_sign = _get(planets.get("sun") or {}, "sign", "name")
    if sun_sign:
        hi.append(f"Sun: {sun_sign}")

    mahas = _get(chart, "dashas", "mahadashas")
    if isinstance(mahas, list) and mahas:
        first = mahas[0]
        lord = str(first.get("lord", "")).title()
        start = first.get("start_iso", "?")
        hi.append(f"Birth Mahadasha: {lord} (from {start})")

    ranking = _get(sections, "shadbala", "ranking")
    if isinstance(ranking, list) and ranking:
        top = ranking[0]
        hi.append(
            "Strongest graha (Shadbala — total is an honest incomplete): "
            f"{str(top.get('planet', '')).title()} "
            f"({top.get('total_rupas', '?')} rupas)")

    yp = _get(sections, "yogas", "summary", "yogas_present")
    if isinstance(yp, list):
        hi.append("Yogas present: " + (", ".join(yp) if yp else "none detected"))
    dp = _get(sections, "yogas", "summary", "doshas_present")
    if isinstance(dp, list):
        hi.append("Doshas present: " + (", ".join(dp) if dp else "none detected"))

    return hi
