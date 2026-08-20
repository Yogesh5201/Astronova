# @astrova/core

The typed boundary between Astrova's deterministic calculation world and
everything downstream — the React Native app, the Phase‑4 AI interpretation
layer, and any other TypeScript consumer.

> **Philosophy (inherited from the whole project):** *Calculate precisely.
> Explain clearly. Personalize deeply. Never invent.*

This package computes nothing astronomical or astrological. It contains no
ephemeris, no math, no data. Its single job is to **describe and check the
SHAPE** of the composite report that the Python engine produces — the dict
emitted by `service.full_report`. It is the TypeScript half of a contract whose
authoritative half is the frozen Python module
[`services/ephemeris/astrova_ephemeris/report_contract.py`](../../services/ephemeris/astrova_ephemeris/report_contract.py).

## Why this exists

`report_contract.py` freezes the shape of the report envelope so it cannot drift
silently. Its own docstring names `@astrova/core` as a downstream consumer of
that contract. The problem: a Python module cannot type‑check TypeScript code,
and a hand‑written TypeScript type will rot the moment the Python contract
changes. So this package mirrors the contract in TypeScript **and proves the
mirror faithful** by a cross‑language agreement test rather than by trust.

The result is that every TypeScript consumer sees exactly the same boundary the
Python engine enforces:

- **Compile time** — `AstrovaReport` and its member types (`report.ts`) describe
  the envelope for the type‑checker and the editor.
- **Run time** — `validateReport` / `assertValidReport` (`validate.ts`) check a
  value at runtime and return the *same path‑tagged violation strings* the Python
  validator returns.

## What it validates (and what it deliberately does not)

Exactly what the Python contract validates: the stable **outer envelope** —
`report_version`, the composite `conventions` block, coarse `chart` presence and
typing, the polymorphic `sections` wrapper (an engine payload *or* an honest
`{ "available": false, "reason": … }` degradation), the `highlights` list, and
the aggregated `verification` block.

It does **not** re‑validate the internals of each engine's section payload (each
derived engine owns its own output contract) nor the full chart body (owned by
`contract.py`). Duplicating those here would create competing sources of truth.

Crucially — and identically to Python — **structural validity says nothing about
astrological verification.** A report can be perfectly valid against this
envelope and still carry sections that are *pending stage‑1 independent
cross‑check*. That status lives in the report's `verification` block and each
engine's own `conventions`, never here.

## API

```ts
import {
  validateReport,     // (report: unknown) => string[]   — never throws, never mutates
  isValidReport,      // (report: unknown) => boolean
  assertValidReport,  // (report: unknown) => void        — throws ReportContractError
  schema,             // () => machine-readable envelope description (mirrors Python schema())
  conventions,        // () => what this layer is/isn't
  DERIVED_SECTIONS,   // the 7 section keys, in canonical order
  isDerivedSection,   // (key: string) => key is DerivedSection
  ReportContractError,
} from "@astrova/core";

import type { AstrovaReport, ReportSection } from "@astrova/core";

const violations = validateReport(maybeReport);
if (violations.length) {
  // e.g. "report.report_version: expected 1 (int), got True (bool)"
  //      "report.sections: unknown section key 'foo' (allowed: vargas, aspects, …)"
}
```

`validateReport` returns an empty array for a conforming report and, otherwise, a
list of human‑readable, path‑tagged violations. It never throws and never mutates
its input — you can hand it `null`, a number, or any malformed value and get back
a description of what is wrong. `assertValidReport` throws `ReportContractError`
(carrying the full `violations` array) when the report does not conform; a failure
there means the deterministic layer promised a shape it did not deliver — fix the
producer, never loosen the contract to make it pass.

## How it is verified — without a type‑checker

This package is written to be verifiable *offline*, where the npm registry and a
`tsc` install may be unavailable. Correctness is proven by **behavioural identity
with the Python reference**, not by types alone:

1. [`test/gen_fixtures.py`](test/gen_fixtures.py) builds a broad matrix of report
   documents — one clean report plus a mangled variant for (nearly) every
   violation branch — and records, for each, the exact violations the **Python**
   validator emits. It never fabricates the expected result; it asks the real
   `report_contract.validate_report`.
2. [`test/agreement.ts`](test/agreement.ts) runs the **TypeScript** validator over
   the identical documents (Node ≥ 22 runs `.ts` sources directly via type
   stripping) and asserts, per case, that its sorted violation list is
   byte‑for‑byte equal to the Python list — and that `schema()` deep‑equals the
   Python `schema()`.

If either implementation drifts — a changed message, a missing branch, a
divergent type rule, or a version/section mismatch — the agreement test fails
loudly. To make the exact strings match, `src/py.ts` reproduces the two Python
builtins whose output leaks into the messages (`type(v).__name__` and `repr(v)`).

### Run it

```bash
# from packages/core
npm test            # regenerates fixtures from the live Python contract, then runs agreement
```

`npm test` runs a `pretest` step (`python3 test/gen_fixtures.py`) so the reference
is regenerated against the current Python contract every run — the test cannot
pass against a stale reference. On **Windows**, if `python3` is not on PATH, run
the two steps explicitly:

```powershell
python test\gen_fixtures.py     # or: py test\gen_fixtures.py
node test\agreement.ts
```

`npm run test:only` runs `agreement.ts` against the committed `fixtures.json`
without regenerating (useful in a pure‑Node/CI context that lacks the Python
engine). When a `tsc` is available, `npm run typecheck` type‑checks the sources
(`noEmit`); it is not required to run the tests.

## Consumption model

`@astrova/core` is a **source‑first** package: its `exports` point at the `.ts`
sources (`src/index.ts`). It is consumed either by a bundler/transpiler in the
monorepo (Metro for the app, `tsc` for type‑checking) or directly by Node ≥ 22.6
via native TypeScript type‑stripping. Relative imports therefore use explicit
`.ts` extensions, which is what Node's resolver requires. The package has **zero
runtime dependencies**.

## Layout

```
packages/core/
├── src/
│   ├── version.ts    pinned REPORT_CONTRACT_VERSION + DERIVED_SECTIONS universe
│   ├── report.ts     compile-time types for the envelope (AstrovaReport, …)
│   ├── py.ts          Python repr()/type().__name__ mirrors (for exact messages)
│   ├── validate.ts   the runtime validator — exact mirror of report_contract.py
│   ├── errors.ts     AstrovaError / ReportContractError
│   └── index.ts      public surface
├── test/
│   ├── gen_fixtures.py   producer: Python contract → fixtures.json
│   ├── agreement.ts      consumer: asserts TS == Python across the matrix
│   └── fixtures.json     generated reference (committed for pure-Node runs)
├── package.json
├── tsconfig.json
└── README.md
```
