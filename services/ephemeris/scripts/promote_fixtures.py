#!/usr/bin/env python3
"""
Promote engine-generated position fixtures to frozen-golden after an INDEPENDENT
cross-check.

The fixture lifecycle is:

    fixtures/pending/     inputs only, expected = null
      -> generate_fixtures.py (a REAL Swiss Ephemeris run)
    fixtures/generated/   expected filled, status = pending_verification
      -> THIS TOOL, given an independent reference
    fixtures/golden/      status = frozen_golden  (only these gate regression)

Stage 2 of Astrova's verification strategy requires that the engine's numbers be
cross-checked against an INDEPENDENT authority (JPL Horizons, a published
ephemeris, or trusted Jyotish software) before a fixture becomes golden. This
tool automates the compare-and-promote step — and only that step. It does NOT
generate values and it does NOT invent a reference.

Two modes:

  1. EMIT a blank position-reference worksheet from the generated fixtures:

         python scripts/promote_fixtures.py --emit-template

     Fill each field's `value` from your independent source and cite `source`.
     The engine's own value is shown under `_engine_value_reference_only` for
     context ONLY — copying it is circular self-certification.

  2. CROSS-CHECK generated fixtures against a filled worksheet and PROMOTE the
     ones that pass every required field within the fixture's OWN declared
     tolerances:

         python scripts/promote_fixtures.py my_reference.json
         python scripts/promote_fixtures.py my_reference.json --dry-run

Integrity rules enforced here:
  * Tolerances are read ONLY from each fixture's `tolerances` block. There is no
    flag to widen them. A field outside tolerance FAILS — the fixture is not
    promoted and the disagreement is reported for a human to resolve.
  * A fixture is promoted only if it cites a source AND every REQUIRED field is
    present in the reference and passes. You cannot promote a fixture by
    verifying just a couple of its fields.
  * Discrete fields (rashi/nakshatra/pada/utc) must match EXACTLY.

Exit codes:
    0  OK (fixtures promoted, or nothing to do, and no field disagreements)
    2  usage / unreadable input
    3  at least one fixture had a field OUTSIDE tolerance (engine vs reference
       disagree) — resolve by hand, never by widening the tolerance

Needs NO Swiss Ephemeris (it compares already-generated numbers against a file).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

HERE = os.path.dirname(__file__)
FIX = os.path.abspath(os.path.join(HERE, "..", "fixtures"))
GENERATED = os.path.join(FIX, "generated")
GOLDEN = os.path.join(FIX, "golden")
PENDING = os.path.join(FIX, "pending")
DEFAULT_TEMPLATE = os.path.join(FIX, "positions_reference.template.json")

# Angular longitude fields, compared within `longitude_arcsec`.
LONGITUDE_FIELDS = (
    "sun_longitude", "moon_longitude", "mars_longitude", "jupiter_longitude",
    "saturn_longitude", "rahu_longitude", "ketu_longitude", "lagna",
)
# Discrete fields, compared EXACTLY.
DISCRETE_FIELDS = ("utc", "rashi", "moon_rashi", "nakshatra", "nakshatra_pada")
# Every field that must be independently referenced before a fixture is golden.
REQUIRED_FIELDS = LONGITUDE_FIELDS + ("ayanamsha", "julian_day") + \
    ("rashi", "moon_rashi", "nakshatra", "nakshatra_pada")


def _load_dir(path: str) -> dict:
    out = {}
    if not os.path.isdir(path):
        return out
    for fname in sorted(f for f in os.listdir(path) if f.endswith(".json")):
        with open(os.path.join(path, fname), encoding="utf-8") as fh:
            fx = json.load(fh)
        out[fx.get("id", fname[:-5])] = (fname, fx)
    return out


def _ang_diff_deg(a: float, b: float) -> float:
    """Smallest angular separation in degrees (handles the 360/0 wrap)."""
    d = abs(float(a) - float(b)) % 360.0
    return min(d, 360.0 - d)


def _compare_fixture(fx: dict, ref_entry: dict) -> dict:
    """Compare one generated fixture's expected values against a reference entry.
    Tolerances come solely from the fixture. Returns a structured verdict."""
    expected = fx.get("expected", {}) or {}
    tol = fx.get("tolerances", {}) or {}
    ref_values = (ref_entry or {}).get("values", {}) or {}
    source = (ref_entry or {}).get("source")
    source = source if isinstance(source, str) and source.strip() else None

    lon_tol_deg = float(tol.get("longitude_arcsec", 0.0)) / 3600.0
    aya_tol_deg = float(tol.get("ayanamsha_arcsec", 0.0)) / 3600.0
    jd_tol = float(tol.get("julian_day", 0.0))

    fields = []
    missing_required = []
    failing = []

    def _record(name, ok, eng, ref, delta, unit, required, present):
        fields.append({"field": name, "ok": ok, "engine": eng, "reference": ref,
                       "delta": delta, "unit": unit, "required": required,
                       "present": present})

    def _handle_numeric(name, tol_deg, unit, angular, required):
        eng = expected.get(name)
        present = name in ref_values and ref_values[name] is not None
        if not present or eng is None:
            if required:
                missing_required.append(name)
            _record(name, None, eng, ref_values.get(name), None, unit, required, present)
            return
        ref = ref_values[name]
        delta = _ang_diff_deg(eng, ref) if angular else abs(float(eng) - float(ref))
        ok = delta <= tol_deg
        _record(name, ok, eng, ref, delta, unit, required, True)
        if not ok:
            failing.append(name)

    def _handle_discrete(name, required):
        eng = expected.get(name)
        present = name in ref_values and ref_values[name] is not None
        if not present or eng is None:
            if required:
                missing_required.append(name)
            _record(name, None, eng, ref_values.get(name), None, "exact", required, present)
            return
        ref = ref_values[name]
        ok = (eng == ref)
        _record(name, ok, eng, ref, None, "exact", required, True)
        if not ok:
            failing.append(name)

    for name in LONGITUDE_FIELDS:
        _handle_numeric(name, lon_tol_deg, "deg", True, name in REQUIRED_FIELDS)
    _handle_numeric("ayanamsha", aya_tol_deg, "deg", False, True)
    _handle_numeric("julian_day", jd_tol, "day", False, True)
    for name in DISCRETE_FIELDS:
        _handle_discrete(name, name in REQUIRED_FIELDS)

    promotable = bool(source) and not missing_required and not failing
    return {
        "source": source,
        "has_source": bool(source),
        "missing_required": missing_required,
        "failing": failing,
        "promotable": promotable,
        "fields": fields,
    }


def _promote(fname: str, fx: dict, verdict: dict, authority: str) -> dict:
    """Return a golden copy of the fixture with its verification block stamped."""
    gold = json.loads(json.dumps(fx))  # deep copy
    prior = (gold.get("verification") or {}).get("notes", "")
    gold["verification"] = {
        "status": "frozen_golden",
        "source": verdict["source"],
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "notes": (prior + " | independently cross-checked "
                  f"({authority or 'see source'}): every required field within the "
                  "fixture's declared tolerances. Promoted by promote_fixtures.py.").strip(" |"),
    }
    return gold


def _emit_template(generated: dict, out_path: str) -> int:
    if not generated:
        print(f"no generated fixtures found in {GENERATED}", file=sys.stderr)
        print("run generate_fixtures.py first (needs Swiss Ephemeris).", file=sys.stderr)
        return 2
    fixtures = {}
    for fid, (_fname, fx) in generated.items():
        expected = fx.get("expected", {}) or {}
        values = {}
        for name in list(LONGITUDE_FIELDS) + ["ayanamsha", "julian_day"] + list(DISCRETE_FIELDS):
            if expected.get(name) is not None:
                values[name] = None
        fixtures[fid] = {
            "source": "",
            "note": "",
            "values": values,
            "_engine_values_reference_only": {
                k: expected.get(k) for k in values
            },
            "_DO_NOT_COPY": "Fill `values` from an INDEPENDENT source; do not copy "
                            "`_engine_values_reference_only`.",
        }
    bundle = {
        "bundle_kind": "positions",
        "reference_authority": "",
        "prepared_by": "",
        "prepared_at": "",
        "instructions": ("For each fixture, enter each field's independently-sourced "
                         "value in `values` and cite `source`. Longitudes/ayanamsha "
                         "in degrees, julian_day in days. Then run: "
                         "python scripts/promote_fixtures.py <this-file>."),
        "fixtures": fixtures,
    }
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(bundle, fh, indent=2, ensure_ascii=False)
    print(f"Wrote blank position-reference worksheet: {out_path}")
    print(f"  {len(fixtures)} fixture(s). Fill each `value` from an INDEPENDENT "
          f"source and cite it, then re-run without --emit-template.")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(
        description="Cross-check and promote generated position fixtures to golden.")
    p.add_argument("bundle", nargs="?",
                   help="path to a filled position-reference worksheet")
    p.add_argument("--emit-template", action="store_true",
                   help="write a blank worksheet from the generated fixtures instead")
    p.add_argument("--out", default=DEFAULT_TEMPLATE,
                   help=f"output path for --emit-template (default: {DEFAULT_TEMPLATE})")
    p.add_argument("--generated-dir", default=GENERATED,
                   help="directory of generated fixtures (default: fixtures/generated)")
    p.add_argument("--golden-dir", default=GOLDEN,
                   help="directory to write promoted fixtures (default: fixtures/golden)")
    p.add_argument("--dry-run", action="store_true",
                   help="report what would be promoted without writing golden files")
    p.add_argument("--json", action="store_true", help="print machine-readable JSON")
    a = p.parse_args()

    generated = _load_dir(a.generated_dir)

    if a.emit_template:
        return _emit_template(generated, a.out)

    if not a.bundle:
        p.error("provide a reference worksheet, or use --emit-template")
    if not os.path.exists(a.bundle):
        print(f"no such file: {a.bundle}", file=sys.stderr)
        return 2
    try:
        with open(a.bundle, encoding="utf-8") as fh:
            bundle = json.load(fh)
    except (OSError, ValueError) as e:
        print(f"could not read worksheet ({type(e).__name__}): {e}", file=sys.stderr)
        return 2
    if not generated:
        print(f"no generated fixtures in {a.generated_dir}; nothing to promote.",
              file=sys.stderr)
        return 2

    authority = bundle.get("reference_authority") if isinstance(bundle, dict) else None
    ref_fixtures = bundle.get("fixtures", {}) if isinstance(bundle, dict) else {}

    results = []
    any_failing = False
    promoted = []
    for fid, (fname, fx) in generated.items():
        verdict = _compare_fixture(fx, ref_fixtures.get(fid))
        verdict["id"] = fid
        results.append(verdict)
        if verdict["failing"]:
            any_failing = True
        if verdict["promotable"]:
            if not a.dry_run:
                os.makedirs(a.golden_dir, exist_ok=True)
                gold = _promote(fname, fx, verdict, authority or "")
                with open(os.path.join(a.golden_dir, fname), "w", encoding="utf-8") as fh:
                    json.dump(gold, fh, indent=2, ensure_ascii=False)
            promoted.append(fid)

    if a.json:
        print(json.dumps({"authority": authority, "promoted": promoted,
                          "dry_run": a.dry_run, "results": results},
                         indent=2, ensure_ascii=False))
    else:
        print(f"position-fixture cross-check ({len(generated)} generated) — "
              f"authority: {authority or '(none recorded)'}")
        for v in results:
            if v["promotable"]:
                state = "PROMOTED" if not a.dry_run else "WOULD PROMOTE"
            elif v["failing"]:
                state = f"FAIL ({', '.join(v['failing'])})"
            elif not v["has_source"]:
                state = "SKIP (no source cited)"
            else:
                state = f"SKIP (missing: {', '.join(v['missing_required']) or 'n/a'})"
            print(f"  - {v['id']}: {state}")
            for f in v["fields"]:
                if f["ok"] is False:
                    d = f"Δ={f['delta']:.6g}{f['unit']}" if f["delta"] is not None else "≠"
                    print(f"      OUTSIDE TOLERANCE {f['field']}: engine={f['engine']!r} "
                          f"reference={f['reference']!r} {d}")
        print(f"\n{'would promote' if a.dry_run else 'promoted'}: "
              f"{len(promoted)}/{len(generated)}"
              + (f" -> {a.golden_dir}" if promoted and not a.dry_run else ""))
        if any_failing:
            print("Some fields disagree with the independent reference. Resolve by "
                  "hand — never by widening a tolerance.")

    return 3 if any_failing else 0


if __name__ == "__main__":
    raise SystemExit(main())
