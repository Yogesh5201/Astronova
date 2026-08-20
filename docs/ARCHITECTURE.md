# Astrova — Architecture

> **Philosophy:** *Calculate precisely. Explain clearly. Personalize deeply.
> Never invent.*

This document describes Astrova **as it is built today**, not as it is imagined.
Every claim here is backed by code in this repository; where something is planned
but not yet built, it is called out explicitly as such. It is the orientation
document for anyone — a new contributor, the author of the mobile app, the author
of the AI interpretation layer, or a future maintainer — who needs to understand
how the system fits together and, more importantly, *why* it is shaped this way.

## 1. The one idea everything else serves

Astrova draws a hard, load‑bearing line between **calculation** and
**interpretation**.

Calculation is the production of astronomical and astrological *facts* — a
planet's sidereal longitude, the ascendant, a nakshatra and its pada, a
Vimshottari dasha timeline, a divisional‑chart placement. These are objective,
reproducible, and either correct or wrong. They are produced by a deterministic
engine whose only source of astronomical truth is Swiss Ephemeris.

Interpretation is the production of *meaning* — what a placement suggests about a
person, how several factors combine into a narrative, what a period of life might
emphasize. This is the job of a reviewed rule layer and, later, an AI
interpretation layer. Interpretation is downstream, and it is strictly a
*consumer* of already‑computed facts.

The rule that follows from this, and that the entire codebase is built to
enforce, is simple: **the interpreter never computes, guesses, or invents
astronomical data.** If a fact is not present in the structured chart the engine
produced, no downstream layer may conjure it. And if the engine itself cannot
produce a real result, it stops and says so — it never substitutes an
approximation or a fabricated value. This is why the calculation core, its
contract, and its verification harness were built first: everything else in the
product depends on this foundation being correct and trustworthy.

## 2. System shape

At the highest level the system is a pipeline from birth data to interpreted
meaning, with a frozen, language‑neutral contract at each hand‑off:

```
 BirthData ──▶ [ Swiss Ephemeris engine ] ──▶ StructuredChart (facts only)
                                                     │
                                                     ▼
                              [ pure derived engines: vargas, aspects,
                                dignities, ashtakavarga, shadbala, yogas,
                                gochara ]
                                                     │
                                                     ▼
                       service.full_report ──▶ composite report envelope
                                                     │  (frozen by report_contract.py,
                                                     │   mirrored by @astrova/core)
                                                     ▼
                          [ reviewed rule layer + AI interpretation ]  ← planned
                                                     │
                                                     ▼
                                        localized, explained guidance  ← planned
```

Two things are true of every arrow in that diagram. First, the data crossing it
is a plain, serializable structure — never a live object with behavior, never
localized prose, never an opinion. Second, the boundary is *owned* by a specific
module whose job is to freeze and check its shape, so the pieces on either side
can evolve independently without silently drifting apart.

## 3. The calculation core (`services/ephemeris/`)

The calculation core is a Python service. Its defining design decision is that
**Swiss Ephemeris is quarantined in a single module.** Importing the
`astrova_ephemeris` package does *not* import the native library; the engine is
loaded only when a chart is actually calculated. This keeps the large, pure,
offline‑testable surface of the system usable — and unit‑tested — without the
native dependency present at all.

### Pure layers (no native dependency)

A substantial part of the core is deliberately free of any Swiss Ephemeris
import, and is therefore fully testable offline:

- `config.py` — the immutable `CalculationConfig` (sidereal‑only at launch;
  Lahiri ayanamsha, mean node, whole‑sign houses, `swieph` mode by default) and
  the allowed option vocabularies. Every chart stores a snapshot of its config so
  results are reproducible.
- `contract.py` — the `StructuredChart` dataclasses (see
  [DATA_MODEL.md](DATA_MODEL.md)). Pure data, no behavior.
- `bodies.py` — the canonical 12‑body catalog and their mapping to Swiss
  Ephemeris constant *names* (resolved lazily in the engine), including the
  documented node convention (Rahu = Mean Node by default; Ketu derived as
  Rahu + 180°).
- `timezone.py`, `julian.py`, `vedic_math.py`, `invariants.py` — timezone
  resolution, an independent Julian‑day computation used as a cross‑check,
  sign/nakshatra/pada arithmetic, and structural invariants the engine's output
  must satisfy.
- The derived engines (§4) and the report layer (§5) — all pure compositions
  over already‑computed facts.

### The native engine (hard‑fail)

`engine.py` and `service.py` own the Swiss Ephemeris pipeline: resolve config to
native constants, compute positions, build the `StructuredChart`. The engine's
posture is **hard‑fail**: if the native library is missing, if data files are
absent, or if Swiss Ephemeris would silently fall back to a lower‑precision
method when a precise one was requested, the engine raises a specific error
rather than returning a degraded or fabricated result. This is enforced by a
dedicated error taxonomy (`errors.py`, e.g. `SwissEphemerisUnavailableError`,
`EphemerisDataMissingError`, `SilentFallbackDetectedError`) and verified by tests
that confirm the engine *refuses* to produce output when the dependency is
absent.

### The chart contract

The output of the engine is a `StructuredChart`: birth echo, a rich
`CalculationMeta` block (config snapshot, ayanamsha value, Julian day plus an
independent cross‑check value, timezone resolution details, the exact Swiss
Ephemeris flags used, and which ephemeris was *actually* used), the ascendant and
midheaven as `Angle`s, the list of `PlanetPosition`s, the `HouseCusp`s, and an
optional Vimshottari `dashas` timeline. Full detail is in
[DATA_MODEL.md](DATA_MODEL.md). This structure is the contract every downstream
consumer depends on; nothing downstream reaches past it to the astronomy library.

## 4. The derived engines

On top of the positional chart sit seven **pure** derived engines. None of them
introduces new astronomical data; each is a deterministic transformation of facts
the chart already contains, and each carries its *own* `conventions()` describing
what it computes and — critically — what its verification status is.

The seven sections, in their canonical presentation order, are divisional charts
(`vargas`), aspects / graha drishti (`aspects`), dignities and planetary
relationships (`dignities`), `ashtakavarga`, six‑fold strength (`shadbala`),
`yogas` and doshas, and transits (`gochara`). Gochara is last and is the only one
that needs a second (transit) chart, so it is omitted unless one is supplied.

The integrity principle shows up here too. Where a section relies on a convention
that has not yet been independently cross‑checked against trusted Jyotish
software, the engine says so in its `conventions().verification`, and where a
feature would require fabricating a value it does not have, the engine records it
as *deferred* rather than inventing it. A Shadbala total, for instance, is
presented as an honest incomplete rather than a falsely precise number.

## 5. The composite report and its frozen contract

`report.py` and `service.full_report` compose the chart and the seven derived
engines into a single **composite report** — the "whole deterministic picture of
one chart." This layer is pure composition: it adds no astronomical data and no
interpretation. It collects each engine's output *and each engine's own
verification status verbatim*, so the composite can honestly surface which pieces
are asserted‑at‑import, which are pending stage‑1 independent cross‑check, and
which are deferred. It never launders a convention‑flagged section into looking
settled. A section that cannot be computed for a given chart is reported as
`{"available": false, "reason": …}` — never fabricated.

The *shape* of that composite report is frozen by `report_contract.py`. This is
the boundary between the calculation world and everything downstream. The contract
validates the outer envelope — `report_version`, the composite `conventions`,
coarse `chart` presence, the polymorphic `sections` wrapper, the `highlights`
list, and the aggregated `verification` block — without duplicating each engine's
internal payload contract (each engine owns that). The validator is pure,
dependency‑free, never raises, and never mutates its input; it returns a list of
human‑readable, path‑tagged violations. Its version is pinned to the report's
version by an import‑time assertion, so the promise and the checker cannot fall
out of step.

The full envelope shape is documented in [DATA_MODEL.md](DATA_MODEL.md).

## 6. The typed boundary (`packages/core`, `@astrova/core`)

Everything downstream of the composite report is TypeScript — the mobile app and
the AI interpretation layer. `@astrova/core` is the TypeScript half of the report
contract: the compile‑time types for the envelope *and* a runtime validator that
is an exact mirror of the Python `report_contract.py`.

The interesting part is *how the mirror is kept honest*. A hand‑written
TypeScript type would rot the moment the Python contract changed, and a Python
module cannot type‑check TypeScript. So the equivalence is proven by test rather
than trust: a Python fixture generator has the *real* Python validator label a
broad matrix of documents (valid reports plus a mangled variant for essentially
every violation branch), and a Node‑run agreement test asserts that the
TypeScript validator produces byte‑for‑byte identical verdicts — the same
path‑tagged violation strings — and that the two `schema()` descriptions
deep‑equal. If either implementation drifts, the agreement test fails loudly. The
package has zero runtime dependencies. See
[`packages/core/README.md`](../packages/core/README.md) for the API and the
offline verification strategy.

## 7. Verification philosophy

Astrova's verification strategy is deliberately stronger than "the tests pass,"
because for an astrology engine the dangerous failure mode is *confidently wrong
numbers*, not crashes.

The engine's numerical correctness is verified in **two stages**. Stage one is
independent cross‑checking: a value is trusted only when it has been checked
against an independent, authoritative source — never against the engine itself,
and never against a language model. Until that has happened, a value is treated as
*pending stage‑1 independent cross‑check* and is flagged as such all the way up
through the composite report. Stage two is frozen golden regression: once values
are independently confirmed, they are frozen as fixtures and guarded by regression
tests. Tolerances are never widened to make a failing test pass, and reference
values are never fabricated.

The `stage1.py` harness and its `scripts/stage1_crosscheck.py` runner exist
specifically to make stage‑one disciplined and anti‑self‑certifying: the engine's
own output is quarantined so it cannot be mistaken for a reference, an unsourced
match is recorded as *unsourced* rather than *verified*, and the cross‑check never
widens a tolerance. `scripts/promote_fixtures.py` promotes independently confirmed
position fixtures from pending to golden.

Two further disciplines round this out. Every pure layer performs import‑time
self‑checks so a broken invariant is caught the instant the module loads. And the
whole offline suite (currently **621 tests**, with one golden‑regression case
skipped until Swiss Ephemeris is present) runs with no native dependency at all,
so the bulk of the system's correctness is continuously verifiable anywhere.

The honest current status: the offline suite is green and the boundaries are
proven, but the engine's *numerical* validation still awaits a real
`verify_engine.py` run on a machine with `pyswisseph` and `.se1` data files,
followed by the independent cross‑check of the golden fixtures. Structural
validity — a report passing its contract — deliberately says nothing about
astrological verification; those are separate promises, and the system is careful
never to conflate them.

## 8. Repository map

```
astronova/
├── services/ephemeris/            Authoritative calculation service (Python)
│   ├── astrova_ephemeris/
│   │   ├── config.py, contract.py, bodies.py, errors.py   pure foundations
│   │   ├── timezone.py, julian.py, vedic_math.py, invariants.py, envfile.py
│   │   ├── engine.py, service.py          Swiss Ephemeris pipeline (hard-fail)
│   │   ├── dasha.py, vargas.py, aspects.py, dignities.py,
│   │   │   ashtakavarga.py, shadbala.py, yogas.py, gochara.py   derived engines
│   │   ├── report.py, report_contract.py  composite report + frozen envelope
│   │   ├── stage1.py                       stage-1 cross-check harness
│   │   └── cli.py, __main__.py             command-line surface
│   ├── scripts/                    verify_engine, inspect_chart, *_chart,
│   │                               generate_fixtures, promote_fixtures,
│   │                               stage1_crosscheck
│   ├── tests/                      stdlib unittest suites + golden regression
│   ├── fixtures/                   two-stage verification fixtures
│   └── README.md                   ← the deep reference for the engine
├── packages/core/                 @astrova/core — the typed TS boundary
│   ├── src/                        version, report (types), py, validate, errors
│   ├── test/                       gen_fixtures.py, agreement.ts, fixtures.json
│   └── README.md
├── docs/
│   ├── ARCHITECTURE.md             ← this document
│   └── DATA_MODEL.md               the concrete data structures
└── README.md
```

## 9. Execution environments

Two realities are worth stating because they shape how the project is developed
and verified. Development and *numerical* verification happen on a machine with
Swiss Ephemeris installed (`pyswisseph`) and the `.se1` data files provisioned —
this is where `verify_engine.py`, the golden regression, and stage‑one
cross‑checking are meaningful. Meanwhile, the entire pure surface — every layer
above, the derived engines, the report contract, the stage‑1 harness, and the
`@astrova/core` agreement test — is designed to be built and verified *offline*,
with no native dependency and no package registry. That separation is not an
accident; it is what lets the majority of the system be continuously and cheaply
checked while the native‑dependent parts are validated deliberately.

## 10. What is built, and what is planned

Built and verified offline today: the deterministic calculation core with
hard‑fail behavior; the language‑neutral chart contract; all seven derived
engines; the composite report and its frozen, version‑pinned envelope contract;
the stage‑1 cross‑check harness; and the `@astrova/core` typed boundary, proven
identical to the Python contract by a cross‑language agreement test.

Planned for later phases, and deliberately not yet begun because each depends on
the foundation above: the engine's numerical validation run (needs the native
environment); the Expo + React Native mobile app; and the reviewed‑rule and AI
interpretation layers, which will consume the frozen report envelope and whose
defining constraint is already established here — they interpret, they never
compute, and they never invent.
