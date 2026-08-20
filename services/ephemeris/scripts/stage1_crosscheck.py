#!/usr/bin/env python3
"""
Stage-1 independent cross-check runner.

Astrova's rule: single-source recall is NOT verification. Every derived engine
flags its convention-dependent tables/algorithms as "pending stage-1 independent
cross-check". This tool turns that flag into an auditable step.

Two modes:

  1. EMIT a blank reference worksheet for an expert to fill from an INDEPENDENT
     authority (trusted Jyotish software configured with the same conventions, a
     published BPHS edition, JPL Horizons, ...):

         python scripts/stage1_crosscheck.py --emit-template
         python scripts/stage1_crosscheck.py --emit-template --out my_worksheet.json

     The worksheet lists every claim with `value: null`. Fill each `value` from
     the independent source and cite it in `source`. DO NOT copy the
     `_engine_value_reference_only` field — that is the engine's own value and
     copying it is circular self-certification (it will be reported UNSOURCED).

  2. CROSS-CHECK a filled worksheet against the live engine:

         python scripts/stage1_crosscheck.py my_worksheet.json
         python scripts/stage1_crosscheck.py my_worksheet.json --json
         python scripts/stage1_crosscheck.py my_worksheet.json --require-complete

Exit codes:
    0  OK — no mismatches (and, with --require-complete, every convention-flagged
       claim independently verified and the bundle not stale)
    2  usage / unreadable bundle / bad JSON
    3  at least one MISMATCH — the engine and the independent reference disagree.
       Resolve by HAND (fix the engine, or fix a mis-entered reference); never by
       widening a tolerance. This tool will not do it for you.
    4  --require-complete: no mismatches, but convention-flagged claims remain
       PENDING/UNSOURCED, or the bundle is stale (engine tables changed since it
       was prepared)

This tool needs NO Swiss Ephemeris and no network — it checks pure engine tables.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris import stage1

HERE = os.path.dirname(__file__)
DEFAULT_TEMPLATE = os.path.abspath(
    os.path.join(HERE, "..", "fixtures", "stage1", "reference.template.json"))


def _emit_template(out_path: str) -> int:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bundle = stage1.template_bundle()
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(bundle, fh, indent=2, ensure_ascii=False)
    n = len(bundle["claims"])
    flagged = bundle["counts"]["convention_flagged"] if "counts" in bundle else \
        sum(1 for e in bundle["claims"].values() if e.get("tier") == stage1.TIER_FLAGGED)
    print(f"Wrote blank reference worksheet: {out_path}")
    print(f"  {n} claims ({flagged} convention-flagged) — pinned to engine digest "
          f"{bundle['engine_digest'][:16]}…")
    print("NEXT: fill each `value` from an INDEPENDENT source and cite it in "
          "`source`. Do NOT copy `_engine_value_reference_only`.")
    print("THEN: python scripts/stage1_crosscheck.py " + out_path)
    return 0


def _print_report(result: dict) -> None:
    print(stage1.summarize(result))
    mism = [r for r in result["claims"] if r["status"] == stage1.MISMATCH]
    if mism:
        print(f"\nMISMATCHES ({len(mism)}) — resolve by hand, never by widening a "
              f"tolerance:")
        for r in mism:
            print(f"  - {r['id']}")
            print(f"      engine    : {r['engine_value']!r}")
            print(f"      reference : {r['reference_value']!r}  "
                  f"[source: {r['source'] or '(none)'}]")
    pending_flagged = [r for r in result["claims"]
                       if r["tier"] == stage1.TIER_FLAGGED
                       and r["status"] in (stage1.PENDING, stage1.UNSOURCED)]
    if pending_flagged:
        print(f"\nCONVENTION-FLAGGED, NOT YET VERIFIED ({len(pending_flagged)}) — "
              f"these gate production trust:")
        for r in pending_flagged[:40]:
            print(f"  - [{r['status']}] {r['id']}")
        if len(pending_flagged) > 40:
            print(f"  … and {len(pending_flagged) - 40} more")
    if result["stale"]:
        print("\nWARNING: bundle is STALE — the engine tables changed since it was "
              "prepared. Re-review before trusting.")


def main() -> int:
    p = argparse.ArgumentParser(
        description="Stage-1 independent cross-check of engine convention tables.")
    p.add_argument("bundle", nargs="?",
                   help="path to a filled reference worksheet to cross-check")
    p.add_argument("--emit-template", action="store_true",
                   help="write a blank reference worksheet instead of checking")
    p.add_argument("--out", default=DEFAULT_TEMPLATE,
                   help=f"output path for --emit-template (default: {DEFAULT_TEMPLATE})")
    p.add_argument("--json", action="store_true",
                   help="print the full machine-readable result as JSON")
    p.add_argument("--require-complete", action="store_true",
                   help="exit non-zero unless every convention-flagged claim is "
                        "independently verified and the bundle is not stale")
    a = p.parse_args()

    if a.emit_template:
        return _emit_template(a.out)

    if not a.bundle:
        p.error("provide a worksheet to cross-check, or use --emit-template")
    if not os.path.exists(a.bundle):
        print(f"no such file: {a.bundle}", file=sys.stderr)
        return 2
    try:
        with open(a.bundle, encoding="utf-8") as fh:
            bundle = json.load(fh)
    except (OSError, ValueError) as e:
        print(f"could not read worksheet ({type(e).__name__}): {e}", file=sys.stderr)
        return 2

    result = stage1.crosscheck(bundle)

    if a.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        _print_report(result)

    if result["counts"][stage1.MISMATCH] > 0:
        return 3
    if a.require_complete and not result["production_trust"]["ok"]:
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
