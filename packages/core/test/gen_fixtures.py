#!/usr/bin/env python3
"""
Generate the cross-language agreement fixtures for @astrova/core.

This is the PRODUCER side of a two-language equivalence proof. It builds a broad
matrix of report documents — one clean report plus a mangled variant for (nearly)
every violation branch in ``report_contract._check`` and the two custom checks —
and records, for each document, the EXACT list of violations that the *Python*
validator (`report_contract.validate_report`, the frozen source of truth) emits.

It also captures the machine-readable ``schema()`` and ``conventions()`` so the
TypeScript side can assert it reproduces the same contract description, not merely
the same yes/no verdict.

The output is a single JSON file, ``fixtures.json``, consumed by
``test/agreement.ts``. That test runs the TypeScript validator over the identical
documents and asserts, per case, that its sorted violation list is byte-for-byte
equal to the Python list recorded here. Any drift between the two implementations
— a changed message, a missing branch, a divergent type rule — fails the test.

Integrity note: this generator never fabricates the expected violations. It asks
the real Python validator and writes down whatever it says. If a case's `doc` and
its recorded `violations` disagree with reality, that is a bug in the validator we
*want* surfaced, not something to paper over.

Deliberately AVOIDED: JSON cannot distinguish ``1`` from ``1.0``. Python's `const`
check treats ``1.0`` (float) as a violation of the integer const ``1``, but once a
document round-trips through JSON both sides see an integer-valued number. So no
fixture here relies on a float-valued integer to trigger (or avoid) a violation;
that single ambiguity is documented in src/py.ts and test/agreement.ts.
"""
from __future__ import annotations

import copy
import json
import os
import sys
from typing import Callable, Dict, List, Tuple

# Locate the frozen Python contract (services/ephemeris/astrova_ephemeris).
_HERE = os.path.dirname(os.path.abspath(__file__))
_EPHEMERIS = os.path.normpath(os.path.join(_HERE, "..", "..", "..", "services", "ephemeris"))
if _EPHEMERIS not in sys.path:
    sys.path.insert(0, _EPHEMERIS)

from astrova_ephemeris import report as _report  # noqa: E402
from astrova_ephemeris import report_contract as rc  # noqa: E402

SECTIONS = list(_report.DERIVED_SECTIONS)
VERSION = _report.REPORT_VERSION


# --------------------------------------------------------------------------- #
# Canonical VALID report builders. Everything downstream mutates a deep copy of
# one of these, so a mutation can only introduce the single defect it intends.
# --------------------------------------------------------------------------- #
def valid_minimal() -> Dict[str, object]:
    """The smallest report that validates clean (one engine section)."""
    a = SECTIONS[0]
    return {
        "report_version": VERSION,
        "conventions": {
            "system": "astrova_composite_report",
            "report_version": VERSION,
            "scope": "agreement-fixture",
            "sections": list(SECTIONS),
            "verification": "agreement-fixture",
        },
        "chart": {
            "birth": {}, "meta": {}, "ascendant": {}, "midheaven": {},
            "planets": [], "houses": [], "dashas": None,
        },
        "sections": {a: {"conventions": {"system": "x"}}},
        "highlights": ["h"],
        "verification": {
            "note": "n",
            "pending_stage1_crosscheck": [a],
            "deferred": [{"section": a, "name": "x", "reason": "y"}],
            "per_section": [
                {"section": a, "system": "x", "pending_stage1_crosscheck": True},
            ],
        },
    }


def valid_full() -> Dict[str, object]:
    """A richer valid report: every section present, one honestly unavailable,
    extra chart keys (allowed), and per-section entries exercising the optional
    keys (verification / undisputed_asserted / convention_flagged / deferred)."""
    doc = valid_minimal()
    sections: Dict[str, object] = {}
    per_section: List[Dict[str, object]] = []
    for i, s in enumerate(SECTIONS):
        if s == "gochara":
            # An honest degradation — no transit chart supplied.
            sections[s] = {"available": False, "reason": "no transit chart provided"}
            per_section.append({"section": s, "system": None,
                                 "pending_stage1_crosscheck": False})
            continue
        sections[s] = {"conventions": {"system": f"astrova_{s}"}}
        entry: Dict[str, object] = {
            "section": s, "system": f"astrova_{s}",
            "pending_stage1_crosscheck": bool(i % 2),
        }
        # Exercise the optional per-section keys on a couple of entries.
        if i == 0:
            entry["verification"] = "pending stage-1 independent cross-check"
            entry["convention_flagged"] = {"count": 3}
        if i == 1:
            entry["undisputed_asserted"] = ["degrees_per_sign_is_30"]
            entry["deferred"] = [{"name": "some_yoga", "reason": "needs review"}]
        per_section.append(entry)
    doc["sections"] = sections
    doc["chart"]["extra_engine_block"] = {"anything": "allowed here"}  # extra: allow
    doc["verification"] = {
        "note": "aggregate note",
        "pending_stage1_crosscheck": [s for s in SECTIONS if s != "gochara"],
        "deferred": [{"section": SECTIONS[1], "name": "some_yoga", "reason": "needs review"}],
        "per_section": per_section,
    }
    return doc


def valid_available_true_with_conventions() -> Dict[str, object]:
    """`available: true` is not emitted by current code but is tolerated as long
    as the section still carries its engine `conventions`."""
    doc = valid_minimal()
    a = SECTIONS[0]
    doc["sections"] = {a: {"available": True, "conventions": {"system": "x"}}}
    return doc


# --------------------------------------------------------------------------- #
# Mutators: each takes a fresh deep copy of a valid base and introduces exactly
# one (or, for the aggregation cases, a few) defect(s).
# --------------------------------------------------------------------------- #
def _mut(base: Callable[[], Dict[str, object]],
         fn: Callable[[Dict[str, object]], object]) -> object:
    doc = base()
    out = fn(doc)
    # A mutator may return a wholly different value (e.g. non-dict top level);
    # otherwise it mutated `doc` in place and returns None.
    return doc if out is None else out


def build_cases() -> List[Tuple[str, object]]:
    cases: List[Tuple[str, object]] = []

    def add(name: str, base, fn):
        cases.append((name, _mut(base, fn)))

    def add_raw(name: str, value: object):
        cases.append((name, value))

    # ---- Valid documents (must produce zero violations) -------------------- #
    add_raw("valid_minimal", valid_minimal())
    add_raw("valid_full", valid_full())
    add_raw("valid_available_true_with_conventions",
            valid_available_true_with_conventions())

    # ---- Top-level shape --------------------------------------------------- #
    add_raw("top_none", None)
    add_raw("top_int", 42)
    add_raw("top_str", "nope")
    add_raw("top_list", [])
    add("top_extra_key", valid_minimal,
        lambda d: d.__setitem__("surprise", 1))
    add("top_missing_conventions", valid_minimal,
        lambda d: d.pop("conventions"))
    add("top_missing_many", valid_minimal,
        lambda d: [d.pop("conventions"), d.pop("chart"), d.pop("sections")] and None)

    # ---- report_version ---------------------------------------------------- #
    add("report_version_wrong_int", valid_minimal,
        lambda d: d.__setitem__("report_version", -999))
    add("report_version_bool_true", valid_minimal,
        lambda d: d.__setitem__("report_version", True))
    add("report_version_str", valid_minimal,
        lambda d: d.__setitem__("report_version", "1"))
    add("report_version_null", valid_minimal,
        lambda d: d.__setitem__("report_version", None))

    # ---- conventions ------------------------------------------------------- #
    add("conventions_not_dict", valid_minimal,
        lambda d: d.__setitem__("conventions", []))
    add("conventions_system_wrong", valid_minimal,
        lambda d: d["conventions"].__setitem__("system", "something_else"))
    add("conventions_report_version_wrong", valid_minimal,
        lambda d: d["conventions"].__setitem__("report_version", 2))
    add("conventions_scope_wrong_type", valid_minimal,
        lambda d: d["conventions"].__setitem__("scope", 5))
    add("conventions_sections_reordered", valid_minimal,
        lambda d: d["conventions"].__setitem__("sections", list(reversed(SECTIONS))))
    add("conventions_sections_not_list", valid_minimal,
        lambda d: d["conventions"].__setitem__("sections", "vargas"))
    add("conventions_verification_missing", valid_minimal,
        lambda d: d["conventions"].pop("verification"))
    add("conventions_extra_key", valid_minimal,
        lambda d: d["conventions"].__setitem__("extra", 1))

    # ---- chart (coarse; extra keys allowed) -------------------------------- #
    add("chart_missing", valid_minimal, lambda d: d.pop("chart"))
    add("chart_not_dict", valid_minimal, lambda d: d.__setitem__("chart", "x"))
    add("chart_birth_wrong_type", valid_minimal,
        lambda d: d["chart"].__setitem__("birth", []))
    add("chart_planets_not_list", valid_minimal,
        lambda d: d["chart"].__setitem__("planets", {}))
    add("chart_missing_midheaven", valid_minimal,
        lambda d: d["chart"].pop("midheaven"))
    add("chart_extra_key_allowed", valid_minimal,
        lambda d: d["chart"].__setitem__("custom_block", {"ok": True}))
    add("chart_dashas_absent_ok", valid_minimal,
        lambda d: d["chart"].pop("dashas"))

    # ---- sections map ------------------------------------------------------ #
    add("sections_not_dict", valid_minimal,
        lambda d: d.__setitem__("sections", []))
    add("sections_unknown_key", valid_minimal,
        lambda d: d["sections"].__setitem__("foo", {"conventions": {}}))
    add("sections_unknown_key_with_quote", valid_minimal,
        lambda d: d["sections"].__setitem__("va'rgas", {"conventions": {}}))
    add("section_value_not_dict", valid_minimal,
        lambda d: d["sections"].__setitem__(SECTIONS[0], "x"))
    add("section_engine_missing_conventions", valid_minimal,
        lambda d: d["sections"].__setitem__(SECTIONS[0], {"data": 1}))
    add("section_available_not_bool", valid_minimal,
        lambda d: d["sections"].__setitem__(SECTIONS[0], {"available": "yes"}))
    add("section_unavailable_missing_reason", valid_minimal,
        lambda d: d["sections"].__setitem__(SECTIONS[0], {"available": False}))
    add("section_unavailable_reason_wrong_type", valid_minimal,
        lambda d: d["sections"].__setitem__(SECTIONS[0],
                                            {"available": False, "reason": 7}))
    add("section_available_true_missing_conventions", valid_minimal,
        lambda d: d["sections"].__setitem__(SECTIONS[0], {"available": True}))

    # ---- highlights -------------------------------------------------------- #
    add("highlights_not_list", valid_minimal,
        lambda d: d.__setitem__("highlights", "x"))
    add("highlights_item_not_str", valid_minimal,
        lambda d: d.__setitem__("highlights", ["ok", 3, "also ok"]))

    # ---- verification block ------------------------------------------------ #
    add("verification_missing", valid_minimal, lambda d: d.pop("verification"))
    add("verification_not_dict", valid_minimal,
        lambda d: d.__setitem__("verification", []))
    add("verification_note_wrong_type", valid_minimal,
        lambda d: d["verification"].__setitem__("note", 1))
    add("verification_extra_key", valid_minimal,
        lambda d: d["verification"].__setitem__("bogus", 1))
    add("verification_pending_not_list", valid_minimal,
        lambda d: d["verification"].__setitem__("pending_stage1_crosscheck", "x"))
    add("verification_pending_bad_section", valid_minimal,
        lambda d: d["verification"].__setitem__("pending_stage1_crosscheck", ["not_a_section"]))
    add("verification_pending_wrong_item_type", valid_minimal,
        lambda d: d["verification"].__setitem__("pending_stage1_crosscheck", [3]))
    add("verification_deferred_item_extra_key", valid_minimal,
        lambda d: d["verification"]["deferred"][0].__setitem__("oops", 1))
    add("verification_deferred_item_missing_section", valid_minimal,
        lambda d: d["verification"]["deferred"][0].pop("section"))
    add("verification_deferred_name_wrong_type", valid_minimal,
        lambda d: d["verification"]["deferred"][0].__setitem__("name", 5))
    add("verification_deferred_name_null_ok", valid_minimal,
        lambda d: d["verification"]["deferred"][0].__setitem__("name", None))
    add("verification_persection_extra_key", valid_minimal,
        lambda d: d["verification"]["per_section"][0].__setitem__("oops", 1))
    add("verification_persection_missing_pending", valid_minimal,
        lambda d: d["verification"]["per_section"][0].pop("pending_stage1_crosscheck"))
    add("verification_persection_pending_not_bool", valid_minimal,
        lambda d: d["verification"]["per_section"][0].__setitem__("pending_stage1_crosscheck", "no"))
    add("verification_persection_system_null_ok", valid_minimal,
        lambda d: d["verification"]["per_section"][0].__setitem__("system", None))
    add("verification_persection_verification_wrong_type", valid_minimal,
        lambda d: d["verification"]["per_section"][0].__setitem__("verification", 1))

    # ---- multiple simultaneous violations (aggregation + sort order) ------- #
    def many(d: Dict[str, object]) -> None:
        d["report_version"] = "bad"
        d["conventions"].__setitem__("system", "wrong")
        d["highlights"] = [1, 2]
        d["sections"].__setitem__("foo", {"conventions": {}})
        d.__setitem__("extra_top", 1)
    add("many_violations", valid_minimal, many)

    return cases


def main() -> None:
    cases = build_cases()
    payload = {
        "meta": {
            "purpose": "cross-language agreement fixtures for @astrova/core",
            "python_source": "astrova_ephemeris.report_contract.validate_report",
            "report_version": VERSION,
            "sections": SECTIONS,
            "n_cases": len(cases),
        },
        "schema": rc.schema(),
        "conventions": rc.conventions(),
        "cases": [
            {"name": name, "doc": doc, "violations": rc.validate_report(doc)}
            for name, doc in cases
        ],
    }

    out_path = os.path.join(_HERE, "fixtures.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    n_valid = sum(1 for c in payload["cases"] if not c["violations"])
    n_invalid = len(cases) - n_valid
    print(f"wrote {out_path}")
    print(f"  {len(cases)} cases: {n_valid} valid, {n_invalid} invalid")
    print(f"  contract v{VERSION}, {len(SECTIONS)} sections")


if __name__ == "__main__":
    main()
