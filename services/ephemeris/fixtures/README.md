# Astrova chart fixtures

Fixtures are the backbone of the two‑stage verification strategy. They pin the
engine's output to values that have been checked against an **independent
authoritative reference**, so any future change that shifts a number gets caught.

> **Two rules that are never broken:**
> 1. Reference values are **never fabricated**.
> 2. An **LLM is never** used as an astronomical reference.

## Directory layout

```
fixtures/
├── fixtures.schema.json     JSON Schema for every fixture
├── pending/                 stage 0 — inputs only; expected values are null
├── generated/              stage 1 — expected filled from a REAL engine run
└── golden/                 stage 2 — independently verified + frozen
```

Only files in **`golden/`** with status `frozen_golden` gate the regression
suite. `pending/` and `generated/` never do.

## Lifecycle of a fixture

```
 pending_verification        pending_verification         frozen_golden
 (expected = null)     ──▶    (expected = engine)   ──▶    (expected = verified)
 pending/                     generated/                    golden/
        └ author inputs             └ generate_fixtures.py        └ human cross-check
          + boundary case             fills from real calc          against reference,
          notes                       (still NOT trusted)           then promote
```

### Stage 0 — author the input (`pending/`)

Create a fixture with real **inputs** (birth date/time, coordinates, timezone,
calculation config) and a `notes` field describing what it exercises and what the
expected UTC/behaviour is. All astronomy `expected` values stay `null`. The
twelve shipped fixtures exercise:

| # | Fixture | Boundary exercised |
|---|---|---|
| 001 | J2000 reference epoch (Greenwich) | prime meridian, no DST, JD = 2451545.0 |
| 002 | New Delhi, IST | half‑hour offset (UTC+5:30), no DST |
| 003 | New York, EDT | DST active, western longitude |
| 004 | Mumbai leap‑day midnight | leap day + local→UTC date rollback |
| 005 | Auckland, NZDT | date line, southern hemisphere, +13h, year boundary |
| 006 | Tromsø, Norway | high latitude inside the Arctic Circle (ascendant stress) |
| 007 | New York spring‑forward | **nonexistent** local time (DST gap) — must be flagged |
| 008 | New York fall‑back, `fold=0` | **ambiguous** local time, first occurrence (EDT) |
| 009 | New York fall‑back, `fold=1` | same wall clock, second occurrence (EST) — 1h later |
| 010 | Kolkata, 1850 | pre‑1900 lower ephemeris range + historical LMT (+05:53:28) |
| 011 | Pontianak, Indonesia | equator (latitude 0) + backward date rollover |
| 012 | New Delhi, True Node | `node_type=true` config coverage (differential vs 002) |

Fixtures 008/009 are a pair (identical inputs except `fold`) and 012 mirrors 002's
instant with only `node_type` changed — both are designed so the *difference*
between the two is itself a cross‑check.

### Stage 1 — fill from the real engine (`generated/`)

On a machine with `pyswisseph` + `.se1` files:

```bash
cd services/ephemeris
export ASTROVA_EPHE_PATH=/opt/astrova/ephe   # or set … on Windows
python scripts/generate_fixtures.py
```

This runs the **real** engine and writes filled copies to `generated/` with
status `pending_verification`. These values are produced by the code under test,
so they are **not yet trustworthy** — they are a candidate to be checked, not a
reference. `generate_fixtures.py` hard‑fails and writes nothing if Swiss
Ephemeris is unavailable.

### Stage 2 — independently verify, then freeze (`golden/`)

For each generated fixture, compare the values against an **independent**
authoritative source — e.g. JPL Horizons, a published ephemeris, or trusted
Jyotish software configured with the **same conventions** (Lahiri/Chitrapaksha
sidereal, Mean Node, Whole‑Sign). When they agree within tolerance:

1. record where you checked it in `verification.source`,
2. set `verification.status` to `frozen_golden`,
3. move the file to `golden/`.

From then on, `tests/test_engine_regression.py` asserts the live engine still
matches, within each fixture's tolerances.

## Tolerances

Each fixture carries its own numeric tolerances:

| Field | Meaning | Shipped default |
|---|---|---|
| `longitude_arcsec` | max angular error for any longitude (planet, lagna, cusp) | `2.0″` |
| `ayanamsha_arcsec` | max ayanamsha error | `2.0″` |
| `julian_day` | max Julian Day error (days) | `1e-6` |

Tolerances are a **ceiling**. If a change pushes the engine outside a tolerance,
investigate the change — **do not widen the tolerance to make the test pass.**
Discrete fields (nakshatra name, pada, rashi) must match **exactly**.

## Convention: what the derived fields mean

To avoid ambiguity when cross‑checking:

- `rashi` — the **Lagna** (ascendant) sign.
- `moon_rashi` — the **Moon** sign (Janma Rashi).
- `nakshatra` / `nakshatra_pada` — the **Moon's** nakshatra and pada (Janma
  Nakshatra), the standard Vedic meaning.

## Schema

`fixtures.schema.json` defines the required structure. Every fixture has an `id`,
`birth`, `calculation_config`, `expected` (nullable until filled), `tolerances`,
and `verification { status, source, verified_at, notes }`, where `status` is one
of `pending_verification`, `independently_verified`, or `frozen_golden`.
