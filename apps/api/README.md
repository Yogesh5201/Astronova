# Astrova API

A thin, **stateless** HTTP layer over Astrova's deterministic Vedic astrology
engine. It exposes the engine's existing calculations over HTTP and returns the
engine's existing, frozen report envelope — unchanged.

> **Philosophy:** *Calculate precisely. Explain clearly. Personalize deeply.
> Never invent.*

This service performs **no astrology calculations of its own**. Every number it
returns is produced by the engine in [`services/ephemeris`](../../services/ephemeris/).
The API only validates HTTP input, forwards it to the engine, and serializes the
engine's response. The request flow is deliberately linear:

```
HTTP request → request validation → existing engine → existing report contract → HTTP response
```

## What this layer is (and is not)

It **is** a stateless adapter: request validation, a single call into the
engine, and the engine's report envelope returned verbatim. It holds the
calculation/interpretation boundary the rest of Astrova is built on — it forwards
facts, it never manufactures them.

It is **not**, by deliberate design, any of the following: a database, user
accounts, authentication, sessions, or any cloud persistence. There are no DB
models and no migrations. The mobile app will persist charts in local device
storage in a later phase; the API stays stateless. It is also not a second copy
of the report format — the response shape is owned by the engine's
`report_contract` (and mirrored by `@astrova/core`), never redeclared here.

## Layout

```
apps/api/
├── app/
│   ├── main.py            create_app(): CORS, exception handlers, routers; `app` for uvicorn
│   ├── config.py          stdlib env-based settings (title, version, CORS)
│   ├── engine_bridge.py   the single seam to services/ephemeris (re-exports the engine)
│   ├── errors.py          engine-exception → HTTP status/code mapping (no stack-trace leaks)
│   ├── routes/
│   │   ├── health.py      GET /health   (never touches the engine)
│   │   └── charts.py      POST /api/v1/charts
│   ├── schemas/           Pydantic request models (birth, options) + error-response doc model
│   └── services/
│       └── astrology.py   build_birth_data / calculator seam / compute_report (FastAPI-free)
├── tests/                 stdlib unittest suites (see "Testing")
├── requirements.txt
└── README.md              (this file)
```

## Setup

The API needs its own dependencies **plus** the engine's (which it inherits via
`requirements.txt`). From `apps/api`:

```bash
pip install -r requirements.txt          # fastapi + uvicorn + httpx, and the engine's deps
```

The engine's dependencies include `pyswisseph` (the Swiss Ephemeris binding).
See **[`services/ephemeris/README.md`](../../services/ephemeris/README.md)** for
provisioning the Swiss Ephemeris `.se1` **data files** and setting
`ASTROVA_EPHE_PATH` — required for real chart calculation at full precision.

### Windows

```bat
cd apps\api
py -m pip install -r requirements.txt
py -m uvicorn app.main:app --reload
```

If `python3` is not on your PATH, use `py` (the Python launcher) as above. The
engine reads its ephemeris data path from `ASTROVA_EPHE_PATH`; set it for the
current shell before starting the server, e.g.:

```bat
set ASTROVA_EPHE_PATH=C:\astrova\ephe
py -m uvicorn app.main:app --reload
```

## Running the server

From `apps/api`:

```bash
uvicorn app.main:app --reload
```

Then open the interactive API docs at **http://127.0.0.1:8000/docs** (OpenAPI)
or the liveness check at **http://127.0.0.1:8000/health**.

Engine behavior (ayanamsha, house system, node type, ephemeris mode, data path)
is configured on the **engine** side through its own `ASTROVA_*` environment
variables — the API does not duplicate or override them. See the engine README.

## Endpoints

### `GET /health`

A pure process-liveness check. Returns `200` with:

```json
{ "status": "ok" }
```

It does **not** import or invoke the engine, so it stays green even when Swiss
Ephemeris is unavailable — it answers "is the web process up?", not "is the
engine provisioned?".

### `POST /api/v1/charts`

Calculate a sidereal chart and the full composite report for one birth moment.

**Request body** — `birth` is required; `options` is optional. Fields mirror the
engine's `BirthData` and the parameters of `service.full_report` exactly; unknown
fields are rejected.

```json
{
  "birth": {
    "year": 1990, "month": 1, "day": 1,
    "hour": 12, "minute": 0, "second": 0,
    "latitude": 28.6139, "longitude": 77.2090,
    "iana_timezone": "Asia/Kolkata",
    "time_accuracy": "exact",
    "place_label": "New Delhi, India"
  },
  "options": {
    "sections": ["vargas", "aspects", "dignities", "yogas"],
    "vargas": ["D1", "D9"],
    "node_aspects": "seventh_only",
    "mangal_include_second": true,
    "include_nodes_in_moon_yogas": false,
    "dasha_levels": 2
  }
}
```

**Response** — `200` with the engine's frozen report envelope, returned verbatim:

```jsonc
{
  "report_version": 1,
  "conventions": { "system": "astrova_composite_report", "report_version": 1, "...": "..." },
  "chart":       { "birth": { "...": "..." }, "meta": { "...": "..." },
                   "ascendant": { "...": "..." }, "planets": [ "..." ], "houses": [ "..." ],
                   "dashas": { "...": "..." } },
  "sections": {
    "vargas":    { "conventions": { "...": "..." }, "charts": { "D1": { "...": "..." } } },
    "aspects":   { "conventions": { "...": "..." }, "...": "..." },
    "dignities": { "conventions": { "...": "..." }, "...": "..." },
    "yogas":     { "conventions": { "...": "..." }, "...": "..." },
    "gochara":   { "available": false, "reason": "requires a transit_chart (none provided)" }
  },
  "highlights":   [ "..." ],
  "verification": { "pending_stage1_crosscheck": [ "..." ], "per_section": [ "..." ], "...": "..." }
}
```

The exact envelope shape is documented in
**[`docs/DATA_MODEL.md`](../../docs/DATA_MODEL.md)** §4 and enforced by the
engine's `report_contract.py` (mirrored by `@astrova/core`). A section that
cannot be computed for a given chart is reported honestly as
`{"available": false, "reason": …}` — never fabricated. **Structural validity of
the envelope says nothing about astrological verification**; sections still
carry their own `pending_stage1_crosscheck` status.

> **Scope note — transits (gochara).** The gochara section needs a second
> (transit) chart. v1 computes a natal report only, so gochara is reported as
> `available: false` with a reason. This is a deliberate, documented v1 scope
> decision (not an omission or an invention); a transit input can be added in a
> later revision without breaking the envelope.

### Error format

Every error uses one uniform envelope; Python stack traces and internal details
are never exposed:

```json
{ "error": { "code": "invalid_birth_data", "message": "latitude out of range: 200.0" } }
```

For request-validation failures (`422`) the body additionally carries a
`details` array of per-field problems. The status/code mapping:

| Situation                                                        | Status | `code` |
| ---------------------------------------------------------------- | -----: | ------ |
| Malformed/missing fields, out-of-range numbers                   |    422 | `validation_error` |
| Bad birth data caught by the engine (lat/lon, calendar, …)       |    422 | `invalid_birth_data` |
| Unresolvable IANA timezone                                       |    422 | `timezone_resolution_failed` |
| Swiss Ephemeris binding not installed on the server              |    503 | `engine_unavailable` |
| Ephemeris `.se1` data files missing on the server                |    503 | `ephemeris_data_missing` |
| Engine would silently drop precision (refused)                   |    503 | `ephemeris_precision_unavailable` |
| Engine calculation failed with valid input                       |    500 | `calculation_failed` |
| Broken internal invariant / misconfiguration / unexpected error  |    500 | `chart_validation_failed`, `report_contract_failed`, `configuration_error`, `engine_error`, `internal_error` |

## Testing

The suite is plain-stdlib `unittest` (matching the engine — no pytest). From
`apps/api`:

```bash
python tests/run_tests.py
```

The tests come in tiers, and each tier **skips cleanly** when its dependency is
absent (the runner reports skips, it does not fail them):

- **Pure logic — runs anywhere, no dependencies.** Birth-data mapping and
  calendar validation, the engine-exception → HTTP mapping, and the
  report-composition + **report-contract regression** check
  (`build_valid_chart → compute_report → validate_report`, asserting the API's
  report stays compatible with the engine's frozen contract).
- **HTTP layer — requires `fastapi` + `httpx`.** Uses Starlette's `TestClient`
  and FastAPI `dependency_overrides` to inject an **offline** chart builder, so
  the full request path (`/health`, validation errors, and a successful
  `POST /api/v1/charts`) is exercised **without** Swiss Ephemeris. Includes a
  regression test asserting the HTTP response body passes `validate_report`.
- **Real-engine integration — requires `fastapi` + `pyswisseph`.** Drives
  `POST /api/v1/charts` through the actual engine end to end. (Uses `moshier`
  mode, which needs the `pyswisseph` binding but not `.se1` data files.)

### Run the complete project test suite

The API tests are additive — they do not touch the engine's existing suite. To
run everything:

```bash
# 1) the engine's full offline suite (621 tests, 1 skipped pending swisseph)
python services/ephemeris/tests/run_tests.py

# 2) this API's suite
python apps/api/tests/run_tests.py

# 3) the @astrova/core cross-language agreement suite (from packages/core)
cd packages/core && npm test
```

## CORS

Development defaults are permissive so local app work is frictionless:
`allow_origins=["*"]`, credentials **off** (the API is stateless and uses no
cookies/auth, which also keeps a `"*"` origin valid in browsers). Tighten for
production by setting a comma-separated allowlist:

```bash
export ASTROVA_API_CORS_ORIGINS="https://app.astrova.example,https://admin.astrova.example"
```

## License

This layer imports the engine and therefore inherits **AGPL-3.0-or-later** from
Swiss Ephemeris unless a Swiss Ephemeris Professional License is acquired. Read
the licensing section of the engine README before any commercial distribution.
