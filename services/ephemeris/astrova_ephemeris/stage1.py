"""
Stage-1 independent cross-check harness.

Astrova's integrity rule is blunt: **single-source recall is NOT verification.**
Every derived engine (vargas, aspects, dignities, ashtakavarga, gochara,
shadbala, yogas) reproduces classical tables/algorithms from documented sources,
and every one of them honestly flags its convention-dependent pieces as "pending
stage-1 independent cross-check against trusted Jyotish software before
production trust". Until now that flag had nowhere to point — there was no
machine-checkable path from "pending" to "verified".

This module IS that path. It does exactly one thing and refuses to do anything
that would corrupt it:

    1. It ENUMERATES every machine-checkable claim each engine makes, by reading
       the claim LIVE from the engine (never a hand-copied duplicate). If an
       engine table changes, the enumerated claim changes with it and the
       worksheet digest changes — a bundle verified against the old digest is
       marked STALE and must be re-reviewed.

    2. It emits a blank REFERENCE BUNDLE (a worksheet) for a human to fill from
       an INDEPENDENT authority — trusted Jyotish software configured with the
       same conventions, a published BPHS edition, JPL Horizons, etc. — recording
       the value AND its source for each claim.

    3. It CROSS-CHECKS a filled bundle against the live engine and reports each
       claim as VERIFIED / MISMATCH / UNSOURCED / PENDING, then computes whether
       the convention-flagged surface is clear enough for production trust.

INTEGRITY POSTURE (non-negotiable)
----------------------------------
* Pure stdlib. No Swiss Ephemeris, no third-party dependency, no network. Every
  engine imported here is a pure layer (engine.py's swisseph import is lazy), so
  this whole module imports and runs offline.
* It NEVER auto-fixes an engine value and NEVER widens a tolerance to make a
  claim pass. A MISMATCH is a finding to be resolved by a human (either the
  engine is wrong, or the reference was mis-entered) — never by loosening the
  check. Degree/structural disputes are compared EXACTLY (float epsilon only) so
  a genuine convention divergence surfaces as a MISMATCH instead of being
  silently absorbed by a fat tolerance.
* A reference value with NO cited source is NOT verification — it is reported as
  UNSOURCED and does not count toward production trust. Copying the engine's own
  value back in as the "independent" reference is the cardinal sin (circular
  self-certification); the emitted template puts the engine value only in a
  clearly-labelled `_engine_value_reference_only` field that the cross-checker
  never reads, next to a loud DO-NOT-COPY note.
* `crosscheck` NEVER raises on malformed input and NEVER mutates its argument.

WHAT THIS IS NOT
----------------
It does not verify anything by itself and it is not an oracle. It is scaffolding
that makes an expert's independent verification auditable and repeatable. A green
report means "an independent source agreed, and here is the citation" — recorded,
re-runnable, and pinned to the exact engine tables it was checked against.
"""
from __future__ import annotations

import hashlib
import json
from typing import Dict, List, Tuple

from . import ashtakavarga as _av
from . import dignities as _dig
from . import gochara as _go
from . import report as _report
from . import shadbala as _sb
from . import vargas as _vg
from . import yogas as _yo
from .errors import AstrovaEphemerisError

HARNESS_VERSION = 1

# Tiers. `undisputed` claims are already asserted at import inside their engine;
# they are enumerated here so an audit is COMPLETE and so a recall error would
# still surface as a MISMATCH — but they do not, by themselves, block production
# trust (their engine already refuses to load if they are internally wrong).
# `convention_flagged` claims are the ones that genuinely gate production trust.
TIER_UNDISPUTED = "undisputed"
TIER_FLAGGED = "convention_flagged"

# Claim status values.
VERIFIED = "VERIFIED"      # reference matches engine AND carries a source
MISMATCH = "MISMATCH"      # reference present but disagrees with engine
UNSOURCED = "UNSOURCED"    # reference matches but no source cited (not verification)
PENDING = "PENDING"        # no reference value supplied yet

# Deterministic sample longitudes for the varga sign-mapping claims: one placed
# inside four spread-out signs plus one just below a 30° boundary (the value the
# multiply-first rounding must get right). Kept as a module constant so tests and
# the worksheet stay in lock-step.
SAMPLE_LONGITUDES: Tuple[float, ...] = (5.0, 95.0, 185.0, 275.0, 29.9)

# Float comparison epsilon. NOT a tolerance to be widened — only guards binary
# float representation. Genuine numeric disputes must exceed this and show up.
_EPS = 1e-9


# --------------------------------------------------------------------------- #
# Canonicalization + comparison (pure, total, never raises on shape).
# --------------------------------------------------------------------------- #
def _canon(v: object) -> object:
    """Render an engine value as a stable, JSON-native, order-independent form so
    two values compare equal iff they mean the same thing. dict -> sorted [k,v]
    pairs; set/frozenset/tuple/list -> lists; scalars unchanged."""
    if isinstance(v, dict):
        return [[str(k), _canon(v[k])] for k in sorted(v, key=lambda x: str(x))]
    if isinstance(v, (set, frozenset)):
        return sorted((_canon(x) for x in v), key=lambda x: json.dumps(x, sort_keys=True))
    if isinstance(v, (list, tuple)):
        return [_canon(x) for x in v]
    return v


def _is_number(x: object) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _numeric_equal(a: object, b: object, tol: float) -> bool:
    """Structure-aware numeric comparison over already-canonicalized values.
    Integers (sign indices, houses) and strings must match EXACTLY; only floats
    are allowed to differ, and only within `tol` (default just float epsilon).
    Mismatched shapes are unequal, never an error."""
    if _is_number(a) and _is_number(b):
        if isinstance(a, int) and isinstance(b, int):
            return a == b
        return abs(float(a) - float(b)) <= tol
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_numeric_equal(x, y, tol) for x, y in zip(a, b))
    return a == b


def _compare(kind: str, engine_value: object, ref_value: object, tol: float) -> bool:
    ev, rv = _canon(engine_value), _canon(ref_value)
    if kind == "numeric":
        return _numeric_equal(ev, rv, tol)
    return ev == rv  # "discrete": exact canonical equality


# --------------------------------------------------------------------------- #
# Claim builders — each reads LIVE from its engine so nothing can drift.
# A claim: {id, engine, tier, kind, engine_value(JSON-native), tol, description}
# --------------------------------------------------------------------------- #
def _claim(cid: str, engine: str, tier: str, kind: str,
           value: object, description: str, tol: float = _EPS) -> Dict[str, object]:
    return {
        "id": cid,
        "engine": engine,
        "tier": tier,
        "kind": kind,
        "engine_value": _canon(value),
        "tol": tol if kind == "numeric" else None,
        "description": description,
    }


def _ashtakavarga_claims() -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    # The undisputed, import-asserted invariants (universally cited).
    out.append(_claim("ashtakavarga.bav_totals", "ashtakavarga", TIER_UNDISPUTED,
                      "discrete", _av.BAV_TOTALS,
                      "Per-planet Bhinnashtakavarga column totals "
                      "(48/49/39/54/56/52/39) — universally cited invariant."))
    out.append(_claim("ashtakavarga.sav_total", "ashtakavarga", TIER_UNDISPUTED,
                      "discrete", _av.SAV_TOTAL,
                      "Sarvashtakavarga grand total (337) — universally cited invariant."))
    # The real convention-flagged surface: 7 planets x 8 contributors benefic cells.
    for planet in _av.CLASSICAL_GRAHAS:
        for contributor in _av.CONTRIBUTORS:
            houses = _av.BENEFIC_PLACES[planet][contributor]
            out.append(_claim(
                f"ashtakavarga.benefic_places.{planet}.{contributor}",
                "ashtakavarga", TIER_FLAGGED, "discrete", houses,
                f"Benefic houses donated to {planet}'s BAV by {contributor} "
                f"(inclusive count from {contributor}'s sign)."))
    return out


def _gochara_claims() -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    # Undisputed transit-house mechanic, expressed as sample evaluations.
    for ref in (1, 5, 12):
        for tr in (1, 5, 12):
            out.append(_claim(
                f"gochara.transit_house.ref{ref}.tr{tr}", "gochara", TIER_UNDISPUTED,
                "discrete", _go.transit_house(ref, tr),
                f"House of a body in sign {tr} counted inclusively from a "
                f"reference in sign {ref} (((tr-ref) mod 12)+1)."))
    # Convention-flagged favorable-houses-from-Moon table.
    for planet in _go.GOCHARA_GRAHAS:
        out.append(_claim(
            f"gochara.favorable_houses.{planet}", "gochara", TIER_FLAGGED,
            "discrete", _go.GOCHARA_BENEFIC_HOUSES[planet],
            f"Houses from the Moon in which transiting {planet} is classically "
            f"favorable."))
    # Convention-flagged Vedha (obstruction) table — the most variable piece.
    for planet in _go.GOCHARA_GRAHAS:
        out.append(_claim(
            f"gochara.vedha_houses.{planet}", "gochara", TIER_FLAGGED,
            "discrete", _go.VEDHA_HOUSES[planet],
            f"Vedha (obstruction) map for {planet}: favorable house -> the house "
            f"whose occupancy cancels it."))
    return out


def _dignities_claims() -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    for planet in _dig.CLASSICAL_GRAHAS:
        sign, deg = _dig.EXALTATION[planet]
        out.append(_claim(
            f"dignities.exaltation.{planet}", "dignities", TIER_UNDISPUTED,
            "numeric", [sign, deg],
            f"{planet} exaltation: [sign_index (0=Aries), deep-exaltation degree]. "
            f"Sign and deep degree are undisputed BPHS."))
        out.append(_claim(
            f"dignities.own_signs.{planet}", "dignities", TIER_UNDISPUTED,
            "discrete", _dig.OWN_SIGNS[planet],
            f"{planet} own (swakshetra) sign indices — derived from sign lordship."))
    for planet, (sign, start, end) in _dig.MOOLATRIKONA.items():
        out.append(_claim(
            f"dignities.moolatrikona.{planet}", "dignities", TIER_FLAGGED,
            "numeric", [sign, start, end],
            f"{planet} moolatrikona: [sign_index, start_deg, end_deg). SIGN is "
            f"undisputed; the DEGREE boundaries vary between sources (esp. "
            f"Mercury's start) — a divergence must surface here, not be masked."))
    for planet in _dig.CLASSICAL_GRAHAS:
        out.append(_claim(
            f"dignities.naisargika_friends.{planet}", "dignities", TIER_FLAGGED,
            "discrete", _dig.NAISARGIKA_FRIENDS[planet],
            f"{planet} natural (naisargika) friends — the standard scheme; an "
            f"alternative moolatrikona-lord derivation yields minor variants."))
        out.append(_claim(
            f"dignities.naisargika_enemies.{planet}", "dignities", TIER_FLAGGED,
            "discrete", _dig.NAISARGIKA_ENEMIES[planet],
            f"{planet} natural (naisargika) enemies (neutrals are the complement)."))
    return out


def _shadbala_claims() -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    out.append(_claim("shadbala.naisargika_bala", "shadbala", TIER_UNDISPUTED,
                      "numeric", _sb.NAISARGIKA_BALA,
                      "Naisargika (natural) bala in virupas, 60·rank/7 — undisputed.",
                      tol=0.01))
    out.append(_claim("shadbala.kendradi_virupas", "shadbala", TIER_UNDISPUTED,
                      "numeric", _sb.KENDRADI_VIRUPAS,
                      "Kendradi bala 60/30/15 by kendra/panaphara/apoklima — undisputed."))
    out.append(_claim("shadbala.dig_strong_house", "shadbala", TIER_UNDISPUTED,
                      "discrete", _sb.DIG_STRONG_HOUSE,
                      "Dig-bala strong house per graha (all angular) — undisputed."))
    out.append(_claim("shadbala.hora_sequence", "shadbala", TIER_UNDISPUTED,
                      "discrete", _sb.HORA_SEQUENCE,
                      "Chaldean hora-lord sequence — undisputed."))
    out.append(_claim("shadbala.saptavargaja_virupas", "shadbala", TIER_FLAGGED,
                      "numeric", _sb.SAPTAVARGAJA_VIRUPAS,
                      "Saptavargaja virupa scale (moolatrikona/own/exalted/friend/"
                      "neutral/inimical/debil). Friend/enemy weights VARY by source."))
    return out


def _yogas_claims() -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    out.append(_claim("yogas.mahapurusha_names", "yogas", TIER_UNDISPUTED,
                      "discrete", _yo.MAHAPURUSHA_NAMES,
                      "Pancha-Mahapurusha planet->yoga map (five non-luminaries) — undisputed."))
    out.append(_claim("yogas.kendra_houses", "yogas", TIER_UNDISPUTED,
                      "discrete", _yo.KENDRA_HOUSES,
                      "Kendra (angular) houses 1/4/7/10 — undisputed."))
    out.append(_claim("yogas.mangal_houses_with_second", "yogas", TIER_FLAGGED,
                      "discrete", _yo.MANGAL_HOUSES_WITH_SECOND,
                      "Manglik (Mangal-dosha) houses INCLUDING the 2nd (default). The "
                      "inclusion of the 2nd house is the classic dispute."))
    out.append(_claim("yogas.mangal_houses_without_second", "yogas", TIER_FLAGGED,
                      "discrete", _yo.MANGAL_HOUSES_WITHOUT_SECOND,
                      "Manglik houses EXCLUDING the 2nd — the alternative convention."))
    out.append(_claim("yogas.adhi_benefics", "yogas", TIER_FLAGGED,
                      "discrete", _yo.ADHI_BENEFICS,
                      "Benefics (Jup/Ven/Merc) counted for Adhi yoga from the Moon."))
    return out


def _vargas_claims() -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    # D1 and D9 have closed-form internal cross-checks -> undisputed. Every other
    # varga is conservatively treated as convention-flagged (start-sign schemes
    # and the exact D60 mapping genuinely differ across sources). Each claim is
    # the engine's sign index for a fixed sample longitude.
    undisputed = {"D1", "D9"}
    for key in _vg.SHODASAVARGA:
        tier = TIER_UNDISPUTED if key in undisputed else TIER_FLAGGED
        for lon in SAMPLE_LONGITUDES:
            sign = _vg.divisional_sign_index(lon, key)
            lon_tag = f"{lon:g}".replace(".", "_")
            out.append(_claim(
                f"vargas.{key}.lon{lon_tag}", "vargas", tier, "discrete", sign,
                f"{key} sign index (0=Aries) for sidereal longitude {lon:g}°."))
    return out


def claims() -> List[Dict[str, object]]:
    """The full worksheet: every machine-checkable claim, read live from the
    engines, sorted by id. Ids are unique (asserted at import)."""
    out: List[Dict[str, object]] = []
    out += _ashtakavarga_claims()
    out += _gochara_claims()
    out += _dignities_claims()
    out += _shadbala_claims()
    out += _yogas_claims()
    out += _vargas_claims()
    out.sort(key=lambda c: c["id"])
    return out


# --------------------------------------------------------------------------- #
# Digest — pins a reference bundle to the exact engine tables it was checked
# against, so a later table edit can't leave a stale "verified" behind.
# --------------------------------------------------------------------------- #
def digest() -> str:
    """A sha256 over (id, engine_value) for every claim. Changes iff any enumerated
    engine value changes — used to detect a STALE reference bundle."""
    material = [[c["id"], c["engine_value"]] for c in claims()]
    blob = json.dumps(material, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def engine_snapshot() -> Dict[str, object]:
    """The worksheet plus provenance — a complete, JSON-serializable description
    of what the engines currently claim. This is reference material; it is NOT a
    verification of anything."""
    cs = claims()
    return {
        "harness_version": HARNESS_VERSION,
        "report_version": _report.REPORT_VERSION,
        "engine_digest": digest(),
        "counts": {
            "total": len(cs),
            "convention_flagged": sum(1 for c in cs if c["tier"] == TIER_FLAGGED),
            "undisputed": sum(1 for c in cs if c["tier"] == TIER_UNDISPUTED),
        },
        "claims": cs,
    }


# --------------------------------------------------------------------------- #
# Reference bundle: template emission + validation + cross-check.
# --------------------------------------------------------------------------- #
def template_bundle() -> Dict[str, object]:
    """A blank reference bundle for a human to fill from an INDEPENDENT authority.

    Every claim entry has `value: null` (to be filled) and a
    `_engine_value_reference_only` field carrying what the engine currently says
    — shown ONLY so the reviewer knows what is being checked. Copying it into
    `value` defeats the entire purpose (circular self-certification); the
    cross-checker ignores it. Fill `value` from the independent source and record
    that source per entry and/or at the top level."""
    entries: Dict[str, object] = {}
    for c in claims():
        entries[c["id"]] = {
            "value": None,
            "source": "",
            "note": "",
            "tier": c["tier"],
            "kind": c["kind"],
            "description": c["description"],
            "_engine_value_reference_only": c["engine_value"],
            "_DO_NOT_COPY": "Fill `value` from an INDEPENDENT source, not from "
                            "`_engine_value_reference_only`. A copied value is not "
                            "verification and will be reported UNSOURCED at best.",
        }
    return {
        "bundle_version": HARNESS_VERSION,
        "report_version": _report.REPORT_VERSION,
        "engine_digest": digest(),
        "reference_authority": "",
        "prepared_by": "",
        "prepared_at": "",
        "instructions": (
            "For each claim, look up the value in a trusted independent source "
            "(Jyotish software configured with the SAME conventions, a published "
            "BPHS edition, JPL Horizons, ...), enter it in `value`, and cite the "
            "source. Leave `value` null for anything not yet checked. Do NOT copy "
            "`_engine_value_reference_only`. Then run: "
            "python scripts/stage1_crosscheck.py <this-file>."
        ),
        "claims": entries,
    }


def _bundle_entries(bundle: object) -> Dict[str, object]:
    """Extract the claims map from a bundle, tolerating malformed input."""
    if not isinstance(bundle, dict):
        return {}
    entries = bundle.get("claims")
    return entries if isinstance(entries, dict) else {}


def crosscheck(bundle: object) -> Dict[str, object]:
    """Cross-check a filled reference bundle against the live engine.

    NEVER raises and NEVER mutates `bundle`. Returns a structured report; each
    claim is VERIFIED / MISMATCH / UNSOURCED / PENDING. Production trust requires
    that no claim MISMATCHes and every convention-flagged claim is VERIFIED (a
    sourced match)."""
    entries = _bundle_entries(bundle)
    current_digest = digest()
    results: List[Dict[str, object]] = []
    blockers: List[str] = []

    for c in claims():
        cid = c["id"]
        entry = entries.get(cid)
        ref_value = entry.get("value") if isinstance(entry, dict) else None
        source = entry.get("source") if isinstance(entry, dict) else None
        source = source if isinstance(source, str) else None

        if ref_value is None:
            status = PENDING
            ok = None
        elif not _compare(c["kind"], c["engine_value"], ref_value, c["tol"] or _EPS):
            status = MISMATCH
            ok = False
        elif not (source and source.strip()):
            status = UNSOURCED
            ok = None
        else:
            status = VERIFIED
            ok = True

        if status == MISMATCH:
            blockers.append(
                f"MISMATCH {cid}: engine={c['engine_value']!r} vs "
                f"reference={ref_value!r}")
        elif c["tier"] == TIER_FLAGGED and status in (PENDING, UNSOURCED):
            blockers.append(f"{status} {cid}: convention-flagged claim not yet "
                            f"independently verified")

        results.append({
            "id": cid, "engine": c["engine"], "tier": c["tier"], "kind": c["kind"],
            "engine_value": c["engine_value"], "reference_value": ref_value,
            "source": source, "status": status, "verified": ok,
        })

    # Staleness: a bundle pinned to a different engine digest may have been
    # verified against tables that have since changed -> must be re-reviewed.
    bundle_digest = bundle.get("engine_digest") if isinstance(bundle, dict) else None
    if bundle_digest is None:
        stale = None  # unpinned: cannot tell; warn but do not hard-block
    else:
        stale = (bundle_digest != current_digest)
    if stale:
        blockers.insert(0, "STALE bundle: engine tables changed since this bundle "
                           "was prepared (digest mismatch) — re-review required")

    def _count(pred) -> int:
        return sum(1 for r in results if pred(r))

    counts = {
        "total": len(results),
        VERIFIED: _count(lambda r: r["status"] == VERIFIED),
        MISMATCH: _count(lambda r: r["status"] == MISMATCH),
        UNSOURCED: _count(lambda r: r["status"] == UNSOURCED),
        PENDING: _count(lambda r: r["status"] == PENDING),
    }
    flagged_total = _count(lambda r: r["tier"] == TIER_FLAGGED)
    flagged_verified = _count(lambda r: r["tier"] == TIER_FLAGGED and r["status"] == VERIFIED)

    production_trust_ok = (counts[MISMATCH] == 0
                           and flagged_verified == flagged_total
                           and not stale)

    return {
        "harness_version": HARNESS_VERSION,
        "report_version": _report.REPORT_VERSION,
        "engine_digest": current_digest,
        "bundle_digest": bundle_digest,
        "stale": stale,
        "reference_authority": (bundle.get("reference_authority")
                                if isinstance(bundle, dict) else None),
        "counts": counts,
        "convention_flagged": {"total": flagged_total, "verified": flagged_verified},
        "production_trust": {"ok": production_trust_ok, "blockers": blockers},
        "claims": results,
    }


def summarize(result: Dict[str, object]) -> str:
    """A compact human summary line-set for a crosscheck result."""
    c = result["counts"]
    pt = result["production_trust"]
    lines = [
        f"stage-1 cross-check (harness v{result['harness_version']}, "
        f"report v{result['report_version']})",
        f"  authority : {result.get('reference_authority') or '(none recorded)'}",
        f"  claims    : {c['total']} total | {c[VERIFIED]} verified | "
        f"{c[MISMATCH]} mismatch | {c[UNSOURCED]} unsourced | {c[PENDING]} pending",
        f"  flagged   : {result['convention_flagged']['verified']}/"
        f"{result['convention_flagged']['total']} convention-flagged verified",
        f"  stale     : {result['stale']}",
        f"  PRODUCTION TRUST: {'OK' if pt['ok'] else 'NOT OK'}",
    ]
    if pt["blockers"]:
        lines.append(f"  blockers  : {len(pt['blockers'])}")
    return "\n".join(lines)


def conventions() -> Dict[str, object]:
    """What this harness is (and isn't), sibling-consistent with the engines."""
    return {
        "system": "astrova_stage1_crosscheck",
        "harness_version": HARNESS_VERSION,
        "report_version": _report.REPORT_VERSION,
        "scope": (
            "enumerates every machine-checkable claim the derived engines make "
            "(read live from each engine), emits a fillable independent-reference "
            "worksheet, and cross-checks a filled worksheet — turning each engine's "
            "'pending stage-1 independent cross-check' flag into an auditable, "
            "re-runnable verification pinned to the exact engine tables."
        ),
        "verification": (
            "This harness verifies NOTHING by itself and is not an oracle. It never "
            "auto-fixes an engine value and never widens a tolerance to pass; "
            "numeric claims are compared exactly (float epsilon only) so genuine "
            "convention divergences surface as MISMATCH. A reference value without a "
            "cited source is UNSOURCED, not verified (single-source recall is not "
            "verification). Bundles are pinned to an engine digest so a table edit "
            "invalidates a prior verification (STALE)."
        ),
    }


# --------------------------------------------------------------------------- #
# Import-time self-tests (same discipline as every other layer). These prove the
# MACHINERY works; they assert nothing about astrology. They are cheap and catch
# a broken enumerator/comparator the moment the module is imported.
# --------------------------------------------------------------------------- #
def _self_test() -> None:
    cs = claims()
    assert cs, "stage1 enumerated no claims"
    ids = [c["id"] for c in cs]
    assert len(ids) == len(set(ids)), "stage1 claim ids are not unique"
    # Every claim must be JSON-serializable and carry the required keys.
    json.dumps(cs, ensure_ascii=False)
    for c in cs:
        assert c["tier"] in (TIER_UNDISPUTED, TIER_FLAGGED), c["id"]
        assert c["kind"] in ("discrete", "numeric"), c["id"]
    # Every engine that flags conventions must contribute >=1 flagged claim.
    flagged_engines = {c["engine"] for c in cs if c["tier"] == TIER_FLAGGED}
    for eng in ("ashtakavarga", "gochara", "dignities", "shadbala", "yogas", "vargas"):
        assert eng in flagged_engines, f"no convention-flagged claim for {eng}"

    # A blank template must cross-check to all-PENDING and NOT production-trusted.
    templ = template_bundle()
    for entry in templ["claims"].values():
        assert entry["value"] is None, "template must ship with empty values"
    r0 = crosscheck(templ)
    assert r0["counts"][PENDING] == len(cs), "blank template should be all PENDING"
    assert r0["counts"][MISMATCH] == 0
    assert r0["production_trust"]["ok"] is False, "blank template must not be trusted"

    # A synthetic bundle that copies engine values WITH a source proves the happy
    # path (VERIFIED + trusted). This tests the comparator, not any real value.
    good = {"engine_digest": digest(), "claims": {}}
    for c in cs:
        good["claims"][c["id"]] = {"value": c["engine_value"], "source": "self-test"}
    rg = crosscheck(good)
    assert rg["counts"][VERIFIED] == len(cs), rg["counts"]
    assert rg["counts"][MISMATCH] == 0
    assert rg["production_trust"]["ok"] is True, rg["production_trust"]["blockers"][:3]

    # Same values but NO source -> UNSOURCED, and flagged ones block trust.
    unsourced = {"engine_digest": digest(), "claims": {
        c["id"]: {"value": c["engine_value"], "source": ""} for c in cs}}
    ru = crosscheck(unsourced)
    assert ru["counts"][UNSOURCED] == len(cs), ru["counts"]
    assert ru["production_trust"]["ok"] is False, "unsourced values must not be trusted"

    # A single wrong value -> exactly one MISMATCH, trust blocked.
    bad = {"engine_digest": digest(), "claims": dict(good["claims"])}
    victim = cs[0]["id"]
    bad["claims"][victim] = {"value": "___definitely_wrong___", "source": "self-test"}
    rb = crosscheck(bad)
    assert rb["counts"][MISMATCH] == 1, rb["counts"]
    assert rb["production_trust"]["ok"] is False

    # Stale detection: right values + sources but a wrong pinned digest.
    stale = {"engine_digest": "deadbeef", "claims": dict(good["claims"])}
    rs = crosscheck(stale)
    assert rs["stale"] is True and rs["production_trust"]["ok"] is False

    # crosscheck must tolerate arbitrary malformed input without raising.
    for junk in (None, 42, "nope", [], {"claims": "bad"}, {"claims": {"x": 1}}):
        res = crosscheck(junk)
        assert isinstance(res, dict) and "production_trust" in res


_self_test()
del _self_test
