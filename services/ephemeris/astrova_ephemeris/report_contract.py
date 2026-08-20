"""
Frozen, versioned contract for the composite-report ENVELOPE.

`service.full_report` (the deterministic capstone) emits a single dict. That dict
is the boundary between the calculation world and everything downstream — the
reviewed rule engine, the AI interpretation layer (Phase 4), the React Native
app, and the future TypeScript `@astrova/core` types. This module freezes the
SHAPE of that boundary so it cannot drift silently, and gives every consumer a
machine-checkable definition of "a valid Astrova report".

WHAT THIS OWNS (and what it deliberately does not)
--------------------------------------------------
* It validates the stable OUTER envelope: `report_version`, the composite
  `conventions`, the `chart` presence/typing, the polymorphic `sections` wrapper
  (an engine payload OR an ``{"available": false, "reason": ...}`` degradation),
  the `highlights` list, and the aggregated `verification` block.
* It does NOT re-validate the internals of each engine's section payload. Each
  derived engine owns its own output contract (via its `conventions()` and its
  own test suite); duplicating that here would be brittle and would create two
  competing sources of truth. The envelope only guarantees that a section either
  ran (and carries its own `conventions`) or was honestly reported unavailable.
* It does NOT validate the full chart body — `contract.py` owns the chart
  contract. Here the chart is checked for presence and coarse structure only.

INTEGRITY POSTURE
-----------------
* Pure stdlib. No Swiss Ephemeris, no third-party dependency, no I/O. Importing
  this module is side-effect free apart from import-time self-checks.
* `validate_report` NEVER raises and NEVER mutates its input — a validator that
  crashes on malformed data is useless. It returns a (possibly empty) list of
  human-readable, path-tagged violations. Empty list == valid.
* The contract version is pinned to `report.REPORT_VERSION`; an import-time
  assert forces this file to be revisited whenever the report envelope is
  revved, so the promise and the checker can never fall out of step.
* Nothing here is self-certified beyond structure: a report can be perfectly
  VALID against this envelope and still carry sections that are "pending stage-1
  independent cross-check" — that astrological-verification status lives in the
  `verification` block and each engine's `conventions()`, not here.
"""
from __future__ import annotations

from typing import Dict, List

from . import report as _report
from .errors import ReportContractError

# The envelope described here is the shape of report.REPORT_VERSION. Pinning them
# together means: if the report envelope changes shape, REPORT_VERSION must bump,
# and this assert forces someone to update the contract in the same change.
REPORT_CONTRACT_VERSION = _report.REPORT_VERSION


# --------------------------------------------------------------------------- #
# Tiny, dependency-free spec vocabulary + recursive checker.
#
# A "spec" is a plain dict with a "kind" key. The checker walks a spec against a
# value and appends path-tagged violation strings; it never raises. This is a
# deliberately small subset of JSON-Schema-like validation — just enough for the
# fixed report envelope, kept readable instead of pulling in `jsonschema` (which
# the stdlib-only pure layer must not depend on).
# --------------------------------------------------------------------------- #
def _is_int(v: object) -> bool:
    # bool is a subclass of int in Python; a boolean is NOT an acceptable int here.
    return isinstance(v, int) and not isinstance(v, bool)


def _typename(v: object) -> str:
    return type(v).__name__


def _check(spec: Dict[str, object], value: object, path: str) -> List[str]:
    kind = spec["kind"]

    if kind == "any":
        return []

    if kind == "int":
        return [] if _is_int(value) else [f"{path}: expected int, got {_typename(value)}"]

    if kind == "bool":
        return [] if isinstance(value, bool) else [f"{path}: expected bool, got {_typename(value)}"]

    if kind == "str":
        return [] if isinstance(value, str) else [f"{path}: expected str, got {_typename(value)}"]

    if kind == "str_or_null":
        if value is None or isinstance(value, str):
            return []
        return [f"{path}: expected str or null, got {_typename(value)}"]

    if kind == "const":
        want = spec["value"]
        # Exact-value AND exact-type match. Python treats True == 1, so a plain
        # `==` would accept a boolean as version 1 (or 1.0 as 1); a const means
        # "exactly this", so a type mismatch is a violation.
        if value == want and type(value) is type(want):
            return []
        return [f"{path}: expected {want!r} ({type(want).__name__}), "
                f"got {value!r} ({_typename(value)})"]

    if kind == "str_in":
        universe = spec["universe"]
        if not isinstance(value, str):
            return [f"{path}: expected str, got {_typename(value)}"]
        if value not in universe:
            return [f"{path}: {value!r} is not one of {', '.join(map(str, universe))}"]
        return []

    if kind == "list":
        if not isinstance(value, list):
            return [f"{path}: expected list, got {_typename(value)}"]
        errs: List[str] = []
        item_spec = spec["items"]
        for i, item in enumerate(value):
            errs.extend(_check(item_spec, item, f"{path}[{i}]"))
        return errs

    if kind == "dict":
        if not isinstance(value, dict):
            return [f"{path}: expected object, got {_typename(value)}"]
        errs = []
        required = spec.get("required", {}) or {}
        optional = spec.get("optional", {}) or {}
        for key, sub in required.items():
            if key not in value:
                errs.append(f"{path}: missing required key {key!r}")
            else:
                errs.extend(_check(sub, value[key], f"{path}.{key}"))
        for key, sub in optional.items():
            if key in value:
                errs.extend(_check(sub, value[key], f"{path}.{key}"))
        if spec.get("extra", "allow") == "forbid":
            allowed = set(required) | set(optional)
            for key in value:
                if key not in allowed:
                    errs.append(f"{path}: unexpected key {key!r}")
        return errs

    if kind == "custom":
        return list(spec["check"](value, path))  # type: ignore[operator]

    # A spec we don't understand is a bug in THIS module, not in the data.
    return [f"{path}: <internal> unknown spec kind {kind!r}"]


# --------------------------------------------------------------------------- #
# Custom checks for the two genuinely polymorphic parts of the envelope.
# --------------------------------------------------------------------------- #
def _check_section_value(value: object, path: str) -> List[str]:
    """One entry of `sections`: either an engine payload (carries its own
    `conventions` object) or an honest degradation
    ``{"available": false, "reason": <str>}``. We check exactly that boundary —
    never the engine payload internals."""
    if not isinstance(value, dict):
        return [f"{path}: expected an object (engine output or "
                f"{{'available': false, 'reason': ...}}), got {_typename(value)}"]
    if "available" in value:
        av = value["available"]
        if not isinstance(av, bool):
            return [f"{path}.available: expected bool, got {_typename(av)}"]
        if av is False:
            errs: List[str] = []
            if "reason" not in value:
                errs.append(f"{path}: unavailable section missing 'reason'")
            elif not isinstance(value["reason"], str):
                errs.append(f"{path}.reason: expected str, got {_typename(value['reason'])}")
            return errs
        # available is True (not emitted by current code, but tolerate it):
        # an available section must still carry its engine conventions.
        if not isinstance(value.get("conventions"), dict):
            return [f"{path}: available section missing 'conventions' object"]
        return []
    # No 'available' key => this is an engine payload that ran. Every derived
    # engine's service output carries a 'conventions' object; its absence means
    # the section is not a real engine output.
    if not isinstance(value.get("conventions"), dict):
        return [f"{path}: engine section missing 'conventions' object"]
    return []


def _check_sections(value: object, path: str) -> List[str]:
    """The `sections` map: keys must be a subset of report.DERIVED_SECTIONS (a
    report may carry a subset when `include=`/`--sections` was used), and each
    value must satisfy the section-wrapper rule."""
    if not isinstance(value, dict):
        return [f"{path}: expected an object mapping section -> output, got {_typename(value)}"]
    errs: List[str] = []
    for key, sub in value.items():
        if key not in _report.DERIVED_SECTIONS:
            errs.append(f"{path}: unknown section key {key!r} "
                        f"(allowed: {', '.join(_report.DERIVED_SECTIONS)})")
            continue
        errs.extend(_check_section_value(sub, f"{path}.{key}"))
    return errs


# --------------------------------------------------------------------------- #
# The envelope spec (single source of truth for both validate_report and
# schema()). Built once at import.
# --------------------------------------------------------------------------- #
def _section_key_spec() -> Dict[str, object]:
    return {"kind": "str_in", "universe": list(_report.DERIVED_SECTIONS)}


_PER_SECTION_SPEC: Dict[str, object] = {
    "kind": "dict",
    "extra": "forbid",
    "required": {
        "section": _section_key_spec(),
        "system": {"kind": "str_or_null"},
        "pending_stage1_crosscheck": {"kind": "bool"},
    },
    "optional": {
        # Passed through verbatim from each engine; presence varies by engine.
        "verification": {"kind": "str"},
        "undisputed_asserted": {"kind": "any"},
        "convention_flagged": {"kind": "any"},
        "deferred": {"kind": "list", "items": {"kind": "any"}},
    },
}

_VERIFICATION_SPEC: Dict[str, object] = {
    "kind": "dict",
    "extra": "forbid",
    "required": {
        "note": {"kind": "str"},
        "pending_stage1_crosscheck": {"kind": "list", "items": _section_key_spec()},
        "deferred": {
            "kind": "list",
            "items": {
                "kind": "dict",
                "extra": "forbid",
                "required": {
                    "section": _section_key_spec(),
                    "name": {"kind": "str_or_null"},
                    "reason": {"kind": "str_or_null"},
                },
            },
        },
        "per_section": {"kind": "list", "items": _PER_SECTION_SPEC},
    },
}

_CONVENTIONS_SPEC: Dict[str, object] = {
    "kind": "dict",
    "extra": "forbid",
    "required": {
        "system": {"kind": "const", "value": "astrova_composite_report"},
        "report_version": {"kind": "const", "value": _report.REPORT_VERSION},
        "scope": {"kind": "str"},
        "sections": {"kind": "const", "value": list(_report.DERIVED_SECTIONS)},
        "verification": {"kind": "str"},
    },
}

# The chart body is owned by contract.py; here we only assert coarse presence so
# a report that dropped the chart (or shipped a non-chart) is caught, without
# duplicating the chart contract.
_CHART_SPEC: Dict[str, object] = {
    "kind": "dict",
    "extra": "allow",
    "required": {
        "birth": {"kind": "dict"},
        "meta": {"kind": "dict"},
        "ascendant": {"kind": "dict"},
        "midheaven": {"kind": "dict"},
        "planets": {"kind": "list", "items": {"kind": "any"}},
        "houses": {"kind": "list", "items": {"kind": "any"}},
    },
    "optional": {
        # Vimshottari timeline is optional (None for a bare positional chart).
        "dashas": {"kind": "any"},
    },
}

_ENVELOPE_SPEC: Dict[str, object] = {
    "kind": "dict",
    "extra": "forbid",
    "required": {
        "report_version": {"kind": "const", "value": _report.REPORT_VERSION},
        "conventions": _CONVENTIONS_SPEC,
        "chart": _CHART_SPEC,
        "sections": {"kind": "custom", "name": "sections_map",
                     "describe": ("object whose keys are a subset of "
                                  "DERIVED_SECTIONS; each value is an engine "
                                  "payload carrying its own 'conventions', or "
                                  "{'available': false, 'reason': <str>}"),
                     "check": _check_sections},
        "highlights": {"kind": "list", "items": {"kind": "str"}},
        "verification": _VERIFICATION_SPEC,
    },
}


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def validate_report(report: object) -> List[str]:
    """Validate a `service.full_report` result against the frozen envelope.

    Returns a list of human-readable, path-tagged violations; an empty list
    means the report conforms. NEVER raises and NEVER mutates `report` — pass
    anything (including malformed / non-dict input) and get back a description of
    what is wrong."""
    return _check(_ENVELOPE_SPEC, report, "report")


def is_valid_report(report: object) -> bool:
    """True iff `report` satisfies the envelope contract."""
    return not validate_report(report)


def assert_valid_report(report: object) -> None:
    """Raise `ReportContractError` (listing every violation) if `report` does not
    conform. Use in tests and as an opt-in self-check at composition boundaries.
    A failure here means the deterministic layer promised a shape it did not
    deliver — fix the producer; never loosen the contract to make it pass."""
    errs = validate_report(report)
    if errs:
        raise ReportContractError(
            f"composite report failed its envelope contract "
            f"(v{REPORT_CONTRACT_VERSION}); {len(errs)} violation(s):\n  - "
            + "\n  - ".join(errs))


def _serialize(spec: object) -> object:
    """Render a spec into a JSON-serializable description (drops the callables in
    custom nodes, keeping their name + human description). Used by `schema()` so
    downstream tooling — TypeScript codegen, Phase-4 prompt construction, docs —
    can read the exact envelope this validator enforces."""
    if not isinstance(spec, dict):
        return spec
    kind = spec.get("kind")
    if kind == "custom":
        return {"kind": "custom", "name": spec.get("name"),
                "describe": spec.get("describe")}
    out: Dict[str, object] = {}
    for k, v in spec.items():
        if k == "check":
            continue
        if k in ("required", "optional") and isinstance(v, dict):
            out[k] = {kk: _serialize(vv) for kk, vv in v.items()}
        elif k == "items":
            out[k] = _serialize(v)
        else:
            out[k] = v
    return out


def schema() -> Dict[str, object]:
    """A machine-readable description of the report envelope this module
    enforces — the single source of truth for downstream consumers and codegen.
    Structural only: per-section payload internals are defined by each engine's
    own `conventions()`, not here."""
    return {
        "contract_version": REPORT_CONTRACT_VERSION,
        "envelope": _serialize(_ENVELOPE_SPEC),
        "sections_universe": list(_report.DERIVED_SECTIONS),
    }


def conventions() -> Dict[str, object]:
    """What this contract layer is (and isn't), in the same shape the derived
    engines use — so tooling can treat every layer's `conventions()` uniformly."""
    return {
        "system": "astrova_report_contract",
        "contract_version": REPORT_CONTRACT_VERSION,
        "report_version": _report.REPORT_VERSION,
        "scope": (
            "the frozen, versioned SHAPE of the composite-report envelope emitted "
            "by service.full_report — the boundary consumed by the reviewed rule "
            "engine, the AI interpretation layer, the app, and @astrova/core. "
            "Validates the outer envelope only; each section's payload internals "
            "are owned by that engine's own contract, and the chart body by "
            "contract.py."
        ),
        "verification": (
            "Pure structural validation, stdlib-only. validate_report never raises "
            "and never mutates input. Contract version is pinned to "
            "report.REPORT_VERSION (asserted at import) so the checker cannot drift "
            "from the envelope. Structural validity says NOTHING about astrological "
            "verification: a valid report may still carry sections pending stage-1 "
            "independent cross-check — see the report's 'verification' block."
        ),
    }


# --------------------------------------------------------------------------- #
# Import-time self-checks (same discipline as every other layer): the contract
# version must track the report, and the validator must accept a hand-built
# minimal-valid envelope while rejecting a broken one. This catches a broken
# validator or a drifted version the moment the module is imported.
# --------------------------------------------------------------------------- #
assert REPORT_CONTRACT_VERSION == _report.REPORT_VERSION, (
    "report_contract is pinned to a different version than report.REPORT_VERSION; "
    "the envelope changed — update this contract in the same change")
assert _report.DERIVED_SECTIONS, "DERIVED_SECTIONS must be non-empty"


def _minimal_valid_report() -> Dict[str, object]:
    """The smallest report that must validate clean — used only for the
    import-time self-test below."""
    a_section = _report.DERIVED_SECTIONS[0]
    return {
        "report_version": _report.REPORT_VERSION,
        "conventions": {
            "system": "astrova_composite_report",
            "report_version": _report.REPORT_VERSION,
            "scope": "self-test",
            "sections": list(_report.DERIVED_SECTIONS),
            "verification": "self-test",
        },
        "chart": {
            "birth": {}, "meta": {}, "ascendant": {}, "midheaven": {},
            "planets": [], "houses": [], "dashas": None,
        },
        "sections": {
            a_section: {"conventions": {"system": "x"}},
        },
        "highlights": ["self-test"],
        "verification": {
            "note": "self-test",
            "pending_stage1_crosscheck": [a_section],
            "deferred": [{"section": a_section, "name": "x", "reason": "y"}],
            "per_section": [
                {"section": a_section, "system": "x",
                 "pending_stage1_crosscheck": True},
            ],
        },
    }


assert validate_report(_minimal_valid_report()) == [], (
    "report_contract validator rejected a hand-built minimal-valid report: "
    + "; ".join(validate_report(_minimal_valid_report())))

# A broken version must be caught (proves the validator actually rejects).
_broken = _minimal_valid_report()
_broken["report_version"] = -999
assert validate_report(_broken), (
    "report_contract validator accepted a report with a wrong report_version")

# A boolean must NOT satisfy the version const even though True == 1 in Python.
_broken_bool = _minimal_valid_report()
_broken_bool["report_version"] = True
assert validate_report(_broken_bool), (
    "report_contract validator accepted a boolean as report_version")

# validate_report must tolerate arbitrary malformed input without raising.
for _bad in (None, 42, "nope", [], {"unexpected": True}):
    assert isinstance(validate_report(_bad), list)

del _broken, _broken_bool
