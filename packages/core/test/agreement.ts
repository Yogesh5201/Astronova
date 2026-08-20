/**
 * Cross-language agreement test for @astrova/core.
 *
 * This is the CONSUMER side of a two-language equivalence proof (the producer is
 * test/gen_fixtures.py). It loads fixtures.json — a matrix of report documents
 * whose EXPECTED violations were computed by the frozen Python validator
 * (report_contract.validate_report) — runs the TypeScript validator over the
 * identical documents, and asserts, per case, that the two produce the SAME
 * verdict down to the exact violation strings.
 *
 * Why this is the verification strategy: tsc is not available in this offline
 * environment, so we cannot prove correctness by type-checking alone. Instead we
 * prove BEHAVIOURAL identity: node runs the .ts sources directly (v22 type
 * stripping), and equality with the reference Python implementation on a broad
 * matrix — valid reports plus a mangled variant for every violation branch — is
 * the ground truth. If the TS validator ever diverges (a changed message, a
 * missing branch, a different type rule) this test fails loudly.
 *
 * Run:  node test/agreement.ts     (after: python3 test/gen_fixtures.py)
 * Exit: 0 = all agree; 1 = any disagreement or self-check failure.
 */
import { readFileSync } from "node:fs";

import {
  assertValidReport,
  conventions,
  DERIVED_SECTIONS,
  isDerivedSection,
  isSectionUnavailable,
  isValidReport,
  ReportContractError,
  REPORT_CONTRACT_VERSION,
  schema,
  validateReport,
} from "../src/index.ts";
import type { ReportSection } from "../src/index.ts";

// --------------------------------------------------------------------------- //
// Minimal self-contained assertion harness (no test-runner dependency; the
// package has zero deps and the registry is offline).
// --------------------------------------------------------------------------- //
let passed = 0;
const failures: string[] = [];

function ok(cond: boolean, label: string): void {
  if (cond) {
    passed++;
  } else {
    failures.push(label);
  }
}

/** Order-independent structural equality for JSON values — deliberately written
 * standalone (not the SUT's jsonEqual) so the schema check does not lean on the
 * very code it is verifying. */
function deepEqual(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (typeof a !== typeof b) return false;
  if (Array.isArray(a) || Array.isArray(b)) {
    if (!Array.isArray(a) || !Array.isArray(b) || a.length !== b.length) return false;
    return a.every((x, i) => deepEqual(x, b[i]));
  }
  if (a && b && typeof a === "object" && typeof b === "object") {
    const ao = a as Record<string, unknown>;
    const bo = b as Record<string, unknown>;
    const ak = Object.keys(ao).sort();
    const bk = Object.keys(bo).sort();
    if (ak.length !== bk.length || !ak.every((k, i) => k === bk[i])) return false;
    return ak.every((k) => deepEqual(ao[k], bo[k]));
  }
  return false;
}

function diff(expected: string[], actual: string[]): string {
  const missing = expected.filter((x) => !actual.includes(x));
  const extra = actual.filter((x) => !expected.includes(x));
  const parts: string[] = [];
  if (missing.length) parts.push(`    missing (py had, ts lacked):\n      - ${missing.join("\n      - ")}`);
  if (extra.length) parts.push(`    extra (ts had, py lacked):\n      - ${extra.join("\n      - ")}`);
  return parts.join("\n");
}

// --------------------------------------------------------------------------- //
// Load fixtures produced by the Python source of truth.
// --------------------------------------------------------------------------- //
interface Fixture {
  meta: { report_version: number; sections: string[]; n_cases: number };
  schema: unknown;
  conventions: Record<string, unknown>;
  cases: { name: string; doc: unknown; violations: string[] }[];
}

const fixturesUrl = new URL("./fixtures.json", import.meta.url);
let fixtures: Fixture;
try {
  fixtures = JSON.parse(readFileSync(fixturesUrl, "utf-8")) as Fixture;
} catch (err) {
  console.error(
    "Could not read test/fixtures.json. Generate it first:\n" +
      "  python3 test/gen_fixtures.py\n" +
      `(${(err as Error).message})`,
  );
  process.exit(1);
}

// --------------------------------------------------------------------------- //
// 1) Per-case violation agreement — the core of the proof.
// --------------------------------------------------------------------------- //
for (const c of fixtures.cases) {
  const pyViolations = [...c.violations].sort();
  const tsViolationsRaw = validateReport(c.doc);
  const tsViolations = [...tsViolationsRaw].sort();

  const agree =
    pyViolations.length === tsViolations.length &&
    pyViolations.every((v, i) => v === tsViolations[i]);
  ok(agree, `case '${c.name}': violations disagree\n${diff(pyViolations, tsViolations)}`);

  // isValidReport must line up with "no violations".
  ok(
    isValidReport(c.doc) === (c.violations.length === 0),
    `case '${c.name}': isValidReport disagrees with violation count`,
  );

  // validateReport must never mutate its input (deep-equal before/after).
  const before = JSON.parse(JSON.stringify(c.doc ?? null));
  validateReport(c.doc);
  ok(
    deepEqual(before, c.doc ?? null),
    `case '${c.name}': validateReport mutated its input`,
  );

  // assertValidReport must throw iff invalid, and carry the exact violations.
  let threw: ReportContractError | null = null;
  try {
    assertValidReport(c.doc);
  } catch (e) {
    threw = e as ReportContractError;
  }
  if (c.violations.length === 0) {
    ok(threw === null, `case '${c.name}': assertValidReport threw on a valid report`);
  } else {
    ok(threw !== null, `case '${c.name}': assertValidReport did not throw on an invalid report`);
    if (threw) {
      ok(
        threw instanceof ReportContractError,
        `case '${c.name}': thrown error is not a ReportContractError`,
      );
      ok(
        [...threw.violations].sort().join("\n") === pyViolations.join("\n"),
        `case '${c.name}': ReportContractError.violations mismatch`,
      );
      const head =
        `composite report failed its envelope contract ` +
        `(v${REPORT_CONTRACT_VERSION}); ${c.violations.length} violation(s):`;
      ok(
        threw.message.startsWith(head),
        `case '${c.name}': error message header mismatch\n    got: ${threw.message.split("\n")[0]}`,
      );
    }
  }
}

// --------------------------------------------------------------------------- //
// 2) schema() must be byte-identical to Python's (the machine-readable contract).
// --------------------------------------------------------------------------- //
ok(
  deepEqual(schema(), fixtures.schema),
  "schema() does not match the Python report_contract.schema()\n" +
    `    ts: ${JSON.stringify(schema())}\n    py: ${JSON.stringify(fixtures.schema)}`,
);

// --------------------------------------------------------------------------- //
// 3) conventions(): the STABLE, machine-relevant fields must agree. The
//    `verification` prose is intentionally implementation-specific (it describes
//    each language's validator) and is therefore NOT asserted equal.
// --------------------------------------------------------------------------- //
const tsConv = conventions();
const pyConv = fixtures.conventions;
for (const key of ["system", "contract_version", "report_version", "scope"] as const) {
  ok(
    deepEqual((tsConv as Record<string, unknown>)[key], pyConv[key]),
    `conventions().${key} disagrees\n    ts: ${JSON.stringify((tsConv as Record<string, unknown>)[key])}` +
      `\n    py: ${JSON.stringify(pyConv[key])}`,
  );
}

// --------------------------------------------------------------------------- //
// 4) Constants + guards (pure TS-side sanity, independent of Python).
// --------------------------------------------------------------------------- //
ok(REPORT_CONTRACT_VERSION === fixtures.meta.report_version, "REPORT_CONTRACT_VERSION drifted from Python");
ok(
  DERIVED_SECTIONS.length === fixtures.meta.sections.length &&
    DERIVED_SECTIONS.every((s, i) => s === fixtures.meta.sections[i]),
  "DERIVED_SECTIONS drifted from Python (order matters)",
);
ok(isDerivedSection("vargas"), "isDerivedSection('vargas') should be true");
ok(!isDerivedSection("nope"), "isDerivedSection('nope') should be false");

const unavailable: ReportSection = { available: false, reason: "no transit chart" };
const ran: ReportSection = { conventions: { system: "x" } };
ok(isSectionUnavailable(unavailable), "isSectionUnavailable should detect an unavailable section");
ok(!isSectionUnavailable(ran), "isSectionUnavailable should be false for an engine section");

// --------------------------------------------------------------------------- //
// Report.
// --------------------------------------------------------------------------- //
const total = passed + failures.length;
if (failures.length === 0) {
  console.log(
    `@astrova/core agreement: ${passed}/${total} checks passed ` +
      `across ${fixtures.cases.length} fixtures (TS validator == Python validator).`,
  );
  process.exit(0);
} else {
  console.error(`@astrova/core agreement: ${failures.length} FAILURE(S) of ${total} checks:\n`);
  for (const f of failures) console.error("  ✗ " + f);
  process.exit(1);
}
