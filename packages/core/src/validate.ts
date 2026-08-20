/**
 * Runtime validator for the composite-report envelope — an EXACT mirror of the
 * frozen Python `report_contract.py`.
 *
 * `validateReport` NEVER throws and NEVER mutates its input. It returns a
 * (possibly empty) list of human-readable, path-tagged violations; an empty list
 * means the report conforms. The messages are engineered to match the Python
 * validator's strings, so the two implementations can be proven identical by the
 * cross-language agreement test (test/agreement.ts).
 *
 * As in Python, this validates only the OUTER envelope: `report_version`, the
 * composite `conventions`, coarse `chart` presence/typing, the polymorphic
 * `sections` wrapper (engine payload OR `{ available: false, reason }`), the
 * `highlights` list, and the aggregated `verification` block. Each engine's
 * section payload internals are owned by that engine; the chart body by
 * `contract.py`. Structural validity says NOTHING about astrological
 * verification.
 */
import { ReportContractError } from "./errors.ts";
import {
  isIntLike,
  isPlainObject,
  jsonEqual,
  pyRepr,
  pyTypeName,
} from "./py.ts";
import { DERIVED_SECTIONS, REPORT_CONTRACT_VERSION } from "./version.ts";

// --------------------------------------------------------------------------- //
// Tiny, dependency-free spec vocabulary + recursive checker (mirrors Python).
// --------------------------------------------------------------------------- //
type CustomCheck = (value: unknown, path: string) => string[];

export type Spec =
  | { kind: "any" }
  | { kind: "int" }
  | { kind: "bool" }
  | { kind: "str" }
  | { kind: "str_or_null" }
  | { kind: "const"; value: unknown }
  | { kind: "str_in"; universe: readonly string[] }
  | { kind: "list"; items: Spec }
  | {
      kind: "dict";
      required?: Record<string, Spec>;
      optional?: Record<string, Spec>;
      extra?: "allow" | "forbid";
    }
  | { kind: "custom"; name: string; describe: string; check: CustomCheck };

function has(obj: Record<string, unknown>, key: string): boolean {
  return Object.prototype.hasOwnProperty.call(obj, key);
}

function check(spec: Spec, value: unknown, path: string): string[] {
  switch (spec.kind) {
    case "any":
      return [];

    case "int":
      return isIntLike(value)
        ? []
        : [`${path}: expected int, got ${pyTypeName(value)}`];

    case "bool":
      return typeof value === "boolean"
        ? []
        : [`${path}: expected bool, got ${pyTypeName(value)}`];

    case "str":
      return typeof value === "string"
        ? []
        : [`${path}: expected str, got ${pyTypeName(value)}`];

    case "str_or_null":
      if (value === null || typeof value === "string") return [];
      return [`${path}: expected str or null, got ${pyTypeName(value)}`];

    case "const": {
      const want = spec.value;
      // Exact-value AND exact-type match. Python treats True == 1, so a plain
      // equality would accept a boolean as version 1; a `const` means "exactly
      // this", so a type mismatch is a violation.
      if (jsonEqual(value, want) && pyTypeName(value) === pyTypeName(want)) {
        return [];
      }
      return [
        `${path}: expected ${pyRepr(want)} (${pyTypeName(want)}), ` +
          `got ${pyRepr(value)} (${pyTypeName(value)})`,
      ];
    }

    case "str_in": {
      if (typeof value !== "string") {
        return [`${path}: expected str, got ${pyTypeName(value)}`];
      }
      if (!spec.universe.includes(value)) {
        return [`${path}: ${pyRepr(value)} is not one of ${spec.universe.join(", ")}`];
      }
      return [];
    }

    case "list": {
      if (!Array.isArray(value)) {
        return [`${path}: expected list, got ${pyTypeName(value)}`];
      }
      const errs: string[] = [];
      for (let i = 0; i < value.length; i++) {
        errs.push(...check(spec.items, value[i], `${path}[${i}]`));
      }
      return errs;
    }

    case "dict": {
      if (!isPlainObject(value)) {
        return [`${path}: expected object, got ${pyTypeName(value)}`];
      }
      const errs: string[] = [];
      const required = spec.required ?? {};
      const optional = spec.optional ?? {};
      for (const key of Object.keys(required)) {
        if (!has(value, key)) {
          errs.push(`${path}: missing required key ${pyRepr(key)}`);
        } else {
          errs.push(...check(required[key]!, value[key], `${path}.${key}`));
        }
      }
      for (const key of Object.keys(optional)) {
        if (has(value, key)) {
          errs.push(...check(optional[key]!, value[key], `${path}.${key}`));
        }
      }
      if ((spec.extra ?? "allow") === "forbid") {
        const allowed = new Set([...Object.keys(required), ...Object.keys(optional)]);
        for (const key of Object.keys(value)) {
          if (!allowed.has(key)) {
            errs.push(`${path}: unexpected key ${pyRepr(key)}`);
          }
        }
      }
      return errs;
    }

    case "custom":
      return [...spec.check(value, path)];

    default: {
      // A spec we don't understand is a bug in THIS module, not in the data.
      const bad = spec as { kind: unknown };
      return [`${path}: <internal> unknown spec kind ${pyRepr(bad.kind)}`];
    }
  }
}

// --------------------------------------------------------------------------- //
// Custom checks for the two genuinely polymorphic parts of the envelope.
// --------------------------------------------------------------------------- //
function checkSectionValue(value: unknown, path: string): string[] {
  if (!isPlainObject(value)) {
    return [
      `${path}: expected an object (engine output or ` +
        `{'available': false, 'reason': ...}), got ${pyTypeName(value)}`,
    ];
  }
  if (has(value, "available")) {
    const av = value["available"];
    if (typeof av !== "boolean") {
      return [`${path}.available: expected bool, got ${pyTypeName(av)}`];
    }
    if (av === false) {
      const errs: string[] = [];
      if (!has(value, "reason")) {
        errs.push(`${path}: unavailable section missing 'reason'`);
      } else if (typeof value["reason"] !== "string") {
        errs.push(`${path}.reason: expected str, got ${pyTypeName(value["reason"])}`);
      }
      return errs;
    }
    // available is True (not emitted by current code, but tolerated): an
    // available section must still carry its engine conventions.
    if (!isPlainObject(value["conventions"])) {
      return [`${path}: available section missing 'conventions' object`];
    }
    return [];
  }
  // No 'available' key => an engine payload that ran; it must carry conventions.
  if (!isPlainObject(value["conventions"])) {
    return [`${path}: engine section missing 'conventions' object`];
  }
  return [];
}

function checkSections(value: unknown, path: string): string[] {
  if (!isPlainObject(value)) {
    return [`${path}: expected an object mapping section -> output, got ${pyTypeName(value)}`];
  }
  const errs: string[] = [];
  for (const key of Object.keys(value)) {
    if (!DERIVED_SECTIONS.includes(key as (typeof DERIVED_SECTIONS)[number])) {
      errs.push(
        `${path}: unknown section key ${pyRepr(key)} ` +
          `(allowed: ${DERIVED_SECTIONS.join(", ")})`,
      );
      continue;
    }
    errs.push(...checkSectionValue(value[key], `${path}.${key}`));
  }
  return errs;
}

// --------------------------------------------------------------------------- //
// The envelope spec (single source of truth for validateReport and schema()).
// --------------------------------------------------------------------------- //
function sectionKeySpec(): Spec {
  return { kind: "str_in", universe: [...DERIVED_SECTIONS] };
}

const PER_SECTION_SPEC: Spec = {
  kind: "dict",
  extra: "forbid",
  required: {
    section: sectionKeySpec(),
    system: { kind: "str_or_null" },
    pending_stage1_crosscheck: { kind: "bool" },
  },
  optional: {
    verification: { kind: "str" },
    undisputed_asserted: { kind: "any" },
    convention_flagged: { kind: "any" },
    deferred: { kind: "list", items: { kind: "any" } },
  },
};

const VERIFICATION_SPEC: Spec = {
  kind: "dict",
  extra: "forbid",
  required: {
    note: { kind: "str" },
    pending_stage1_crosscheck: { kind: "list", items: sectionKeySpec() },
    deferred: {
      kind: "list",
      items: {
        kind: "dict",
        extra: "forbid",
        required: {
          section: sectionKeySpec(),
          name: { kind: "str_or_null" },
          reason: { kind: "str_or_null" },
        },
      },
    },
    per_section: { kind: "list", items: PER_SECTION_SPEC },
  },
};

const CONVENTIONS_SPEC: Spec = {
  kind: "dict",
  extra: "forbid",
  required: {
    system: { kind: "const", value: "astrova_composite_report" },
    report_version: { kind: "const", value: REPORT_CONTRACT_VERSION },
    scope: { kind: "str" },
    sections: { kind: "const", value: [...DERIVED_SECTIONS] },
    verification: { kind: "str" },
  },
};

const CHART_SPEC: Spec = {
  kind: "dict",
  extra: "allow",
  required: {
    birth: { kind: "dict" },
    meta: { kind: "dict" },
    ascendant: { kind: "dict" },
    midheaven: { kind: "dict" },
    planets: { kind: "list", items: { kind: "any" } },
    houses: { kind: "list", items: { kind: "any" } },
  },
  optional: {
    dashas: { kind: "any" },
  },
};

const ENVELOPE_SPEC: Spec = {
  kind: "dict",
  extra: "forbid",
  required: {
    report_version: { kind: "const", value: REPORT_CONTRACT_VERSION },
    conventions: CONVENTIONS_SPEC,
    chart: CHART_SPEC,
    sections: {
      kind: "custom",
      name: "sections_map",
      describe:
        "object whose keys are a subset of DERIVED_SECTIONS; each value is an " +
        "engine payload carrying its own 'conventions', or {'available': false, " +
        "'reason': <str>}",
      check: checkSections,
    },
    highlights: { kind: "list", items: { kind: "str" } },
    verification: VERIFICATION_SPEC,
  },
};

// --------------------------------------------------------------------------- //
// Public API
// --------------------------------------------------------------------------- //

/**
 * Validate a `service.full_report` result against the frozen envelope. Returns a
 * list of human-readable, path-tagged violations; an empty list means the report
 * conforms. NEVER throws and NEVER mutates `report` — pass anything (including
 * malformed / non-object input) and get back a description of what is wrong.
 */
export function validateReport(report: unknown): string[] {
  return check(ENVELOPE_SPEC, report, "report");
}

/** True iff `report` satisfies the envelope contract. */
export function isValidReport(report: unknown): boolean {
  return validateReport(report).length === 0;
}

/**
 * Throw {@link ReportContractError} (listing every violation) if `report` does
 * not conform. A failure here means the deterministic layer promised a shape it
 * did not deliver — fix the producer; never loosen the contract to make it pass.
 */
export function assertValidReport(report: unknown): void {
  const errs = validateReport(report);
  if (errs.length > 0) {
    const message =
      `composite report failed its envelope contract ` +
      `(v${REPORT_CONTRACT_VERSION}); ${errs.length} violation(s):\n  - ` +
      errs.join("\n  - ");
    throw new ReportContractError(message, errs);
  }
}

// --------------------------------------------------------------------------- //
// schema(): a JSON-serializable description of the enforced envelope, mirroring
// report_contract.schema() so downstream tooling / codegen / docs read the exact
// same contract from either language.
// --------------------------------------------------------------------------- //
type SerializedSpec = Record<string, unknown>;

function serialize(spec: Spec): SerializedSpec {
  if (spec.kind === "custom") {
    return { kind: "custom", name: spec.name, describe: spec.describe };
  }
  const out: SerializedSpec = { kind: spec.kind };
  if (spec.kind === "const") out["value"] = spec.value;
  if (spec.kind === "str_in") out["universe"] = spec.universe;
  if (spec.kind === "list") out["items"] = serialize(spec.items);
  if (spec.kind === "dict") {
    if (spec.extra !== undefined) out["extra"] = spec.extra;
    if (spec.required !== undefined) {
      out["required"] = Object.fromEntries(
        Object.entries(spec.required).map(([k, v]) => [k, serialize(v)]),
      );
    }
    if (spec.optional !== undefined) {
      out["optional"] = Object.fromEntries(
        Object.entries(spec.optional).map(([k, v]) => [k, serialize(v)]),
      );
    }
  }
  return out;
}

/**
 * A machine-readable description of the report envelope this module enforces —
 * the single source of truth for downstream consumers and codegen. Structural
 * only: per-section payload internals are defined by each engine's own
 * conventions, not here.
 */
export function schema(): { contract_version: number; envelope: SerializedSpec; sections_universe: string[] } {
  return {
    contract_version: REPORT_CONTRACT_VERSION,
    envelope: serialize(ENVELOPE_SPEC),
    sections_universe: [...DERIVED_SECTIONS],
  };
}

/**
 * What this contract layer is (and isn't), in the same shape the derived engines
 * use — so tooling can treat every layer's conventions uniformly. Mirrors
 * report_contract.conventions().
 */
export function conventions(): {
  system: string;
  contract_version: number;
  report_version: number;
  scope: string;
  verification: string;
} {
  return {
    system: "astrova_report_contract",
    contract_version: REPORT_CONTRACT_VERSION,
    report_version: REPORT_CONTRACT_VERSION,
    scope:
      "the frozen, versioned SHAPE of the composite-report envelope emitted by " +
      "service.full_report — the boundary consumed by the reviewed rule engine, " +
      "the AI interpretation layer, the app, and @astrova/core. Validates the " +
      "outer envelope only; each section's payload internals are owned by that " +
      "engine's own contract, and the chart body by contract.py.",
    verification:
      "Pure structural validation, zero-dependency. validateReport never throws " +
      "and never mutates input. Contract version is pinned to " +
      "REPORT_CONTRACT_VERSION, an exact mirror of the Python report.REPORT_VERSION, " +
      "and proven identical to the Python validator by a cross-language agreement " +
      "test. Structural validity says NOTHING about astrological verification: a " +
      "valid report may still carry sections pending stage-1 independent " +
      "cross-check — see the report's 'verification' block.",
  };
}
