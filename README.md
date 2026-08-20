# Astrova

A premium, global, AI‑powered Vedic astrology application.

> **Philosophy:** *Calculate precisely. Explain clearly. Personalize deeply.
> Never invent.*

Astrova draws a hard line between **calculation** and **interpretation**:

- A deterministic **astronomical engine** (Swiss Ephemeris) is the single source
  of truth for every number — planetary longitudes, ascendant, houses,
  nakshatras, padas, dashas.
- **AI is only an interpreter.** It receives already‑computed facts and explains
  them. It never computes, guesses, or invents astronomical data.

If the engine cannot produce a real result, it **stops and reports** — it never
substitutes an approximation or a fabricated value.

## Repository layout

```
astronova/
├── services/
│   └── ephemeris/          Authoritative astronomical calculation service (Python)
│       ├── astrova_ephemeris/   engine, contract, config, timezone, invariants …
│       ├── scripts/             verify_engine.py, inspect_chart.py, generate_fixtures.py
│       ├── tests/               stdlib unittest suites + golden regression
│       ├── fixtures/            two-stage verification fixtures
│       └── README.md            ← start here for the engine
├── packages/
│   └── core/               @astrova/core — TypeScript types + runtime validator for
│       │                   the report envelope; an exact, test-proven mirror of the
│       └── README.md       Python report_contract.py (shared by the app and AI layer)
├── apps/
│   ├── api/                FastAPI HTTP layer over the engine (stateless, no DB)
│   │   ├── app/                 main, config, routes/, schemas/, services/, engine_bridge
│   │   ├── tests/               stdlib unittest: pure + HTTP-guarded + integration tiers
│   │   └── README.md            ← start here for the API
│   └── mobile/             Expo + React Native app (TypeScript, local-first)
│       ├── app/                 Expo Router screens (Charts, New chart, Chart, Settings)
│       ├── src/                 api client, storage/repositories seam, stores, theme, UI
│       └── README.md            ← start here for the app
├── docs/                   architecture & design docs
│   ├── ARCHITECTURE.md          the system as-built + the calc/interpretation boundary
│   └── DATA_MODEL.md            StructuredChart + the composite-report envelope
└── .gitignore
```

The deterministic calculation core, its verification harness, and the typed
boundary (`@astrova/core`) were built first, because everything else depends on
those being correct. On top of them sit the stateless HTTP API and the
**mobile app** (Expo + React Native, TypeScript) — a local‑first client that
calculates through the API and stores profiles, charts, and reports on the
device. See [`apps/mobile/README.md`](apps/mobile/README.md).

## Design documentation

For the system as a whole, start with **[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)** —
the calculation‑vs‑interpretation boundary, the layered engine, the composite
report and its frozen contract, and the two‑stage verification philosophy — and
**[`docs/DATA_MODEL.md`](docs/DATA_MODEL.md)** for the concrete structures (the
`StructuredChart` and the composite‑report envelope).

## The ephemeris service

This is the foundation and the current focus. It is built so that Swiss
Ephemeris is isolated in a single module and the rest of the system depends only
on a language‑neutral `StructuredChart` contract.

See **[`services/ephemeris/README.md`](services/ephemeris/README.md)** for setup,
data‑file provisioning, configuration, run commands (Windows and macOS/Linux),
the two‑stage verification strategy, hard‑fail behaviour, and **Swiss Ephemeris
licensing implications for commercial use** (AGPL vs. Professional License).

### Quick start

```bash
cd services/ephemeris
pip install -r requirements.txt          # pyswisseph + tzdata

# run the offline unit/property tests (no data files needed)
python tests/run_tests.py

# provision Swiss Ephemeris .se1 files, then prove the engine really works
export ASTROVA_EPHE_PATH=/opt/astrova/ephe    # set … on Windows
python scripts/verify_engine.py               # prints ENGINE VERIFIED on success
```

## The typed boundary (`@astrova/core`)

The report envelope emitted by the engine is consumed by TypeScript (the app and
the AI interpretation layer). [`packages/core`](packages/core/README.md) provides
the TypeScript types and a **runtime validator** for that envelope — an exact
mirror of the frozen Python `report_contract.py`. The mirror is not taken on
trust: a cross‑language agreement test runs the TypeScript validator and the
Python validator over the same matrix of documents and asserts they produce
byte‑for‑byte identical verdicts. It computes nothing astronomical; it only
checks the *shape* of what the engine produced.

See **[`packages/core/README.md`](packages/core/README.md)** for the API, the
offline verification strategy (Node type‑stripping + cross‑language agreement),
and run commands.

## The HTTP API (`apps/api`)

A thin, **stateless** FastAPI layer that exposes the existing engine over HTTP.
It performs **no astronomy of its own** — every request is validated, converted
to the engine's own input types, passed to the existing `calculate_chart` /
`full_report`, and the engine's frozen report envelope is returned **verbatim**.
There is no database, no accounts, and no sessions by design; the mobile app owns
persistence locally.

- `GET /health` → `{"status": "ok"}` — a pure liveness probe that never touches
  the engine.
- `POST /api/v1/charts` — birth data in, the engine's composite‑report envelope
  out. Request fields and option enums are derived from the engine's own
  constants (sections, vargas, node‑aspect modes), so the API cannot drift from
  what the engine actually accepts. Engine errors are mapped to stable HTTP
  status codes and a uniform `{"error": {...}}` body; internal details and stack
  traces are never leaked to clients.

See **[`apps/api/README.md`](apps/api/README.md)** for install, Windows setup,
running the server (`uvicorn app.main:app --reload`), the endpoint reference with
an example request/response, the error‑code table, and the three‑tier test
strategy.

```bash
cd apps/api
pip install -r requirements.txt          # engine deps + fastapi + uvicorn
python tests/run_tests.py                # pure tier runs offline; HTTP tier needs fastapi
uvicorn app.main:app --reload            # serve locally; docs at /docs
```

## Status

- **Deterministic core (this phase):** implemented. All Swiss‑ephemeris‑free
  layers are unit‑ and property‑tested and green without any native dependency.
  The engine, service, and CLIs are implemented with strict hard‑fail behaviour
  and are verified to refuse fake output when the dependency is absent.
- **Typed boundary (`@astrova/core`):** implemented and verified offline. The
  TypeScript validator is proven byte‑for‑byte identical to the Python
  `report_contract.py` by a cross‑language agreement test (57 fixtures).
- **HTTP API (`apps/api`):** implemented. It wraps the engine without duplicating
  any calculation and returns the engine's contract unchanged. The pure test
  tier (birth‑data mapping, engine‑error → HTTP mapping, and an HTTP‑independent
  contract regression guard) is green offline; the HTTP and real‑engine tiers are
  written and gate on `fastapi`/`httpx`/`pyswisseph` being installed (they run on
  a provisioned machine, not the dependency‑free sandbox).
- **Engine numerical validation:** pending a real `verify_engine.py` run on a
  machine with `pyswisseph` + `.se1` files, followed by independent
  cross‑checking of the golden fixtures.
- **Mobile app (`apps/mobile`):** foundation implemented. An Expo + Expo Router
  app in TypeScript with a local‑first storage layer (device storage behind a
  repository/interface seam), an API client that validates every calculated
  report against `@astrova/core`, and the minimum screens — create a birth
  profile, calculate a chart, view the report, and reopen saved charts. No
  accounts, no cloud, no database. Type‑checks with `tsc --noEmit`; runs on a
  machine with the JS toolchain and a reachable API.
- **AI interpretation layer:** planned for later phases.

## License

The ephemeris service inherits **AGPL‑3.0‑or‑later** from Swiss Ephemeris unless
a Swiss Ephemeris Professional License is acquired. Read the licensing section of
the service README before any commercial distribution.
