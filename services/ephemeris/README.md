# Astrova Ephemeris Service

The **authoritative astronomical calculation service** for Astrova. It is the
single source of truth for every number in a chart — planetary longitudes, the
ascendant, houses, nakshatras, padas. Nothing downstream (the app, the AI
interpretation layer, localization) ever recomputes these values; it consumes
them through a language‑neutral data contract.

> **Design contract:** *Calculate precisely. Explain clearly. Personalize
> deeply. Never invent.* This service owns the first verb. It **never**
> fabricates, mocks, approximates, or LLM‑derives astronomical data. If it
> cannot compute a real result it **stops and reports** rather than guessing.

---

## 1. Role and boundaries

```
 birth data ──▶ [ ephemeris service ] ──▶ StructuredChart (facts only) ──▶ AI / app
                       │
              Swiss Ephemeris (pyswisseph)
              = the only astronomical backend
```

- Planetary positions come **exclusively** from Swiss Ephemeris.
- The AI layer receives a `StructuredChart` and may only *interpret* it. It must
  never introduce a value that is not already in the contract.
- Swiss Ephemeris is **isolated in exactly one module** (`engine.py`). The rest
  of Astrova depends on the `StructuredChart` contract, never on Swiss Ephemeris
  APIs. This keeps the astronomical backend swappable in principle and keeps the
  copyleft surface area small and auditable (see Licensing).

## 2. Module map

| Module | Swiss Ephemeris? | Responsibility |
|---|---|---|
| `config.py` | no | Immutable `CalculationConfig` snapshot (zodiac, ayanamsha, node, houses, mode); validated vocabularies; `from_env()`. |
| `timezone.py` | no | Historical local‑civil‑time → UTC via IANA `zoneinfo`; flags DST gaps/overlaps. |
| `julian.py` | no | Pure Julian Day (UT) — a **cross‑check** against the engine's own `swe.julday`. |
| `vedic_math.py` | no | Pure arithmetic: sign, nakshatra, pada, rashi tables. |
| `dasha.py` | no | Pure Vimshottari dasha timeline (Maha/Antar/Pratyantar) from the Moon's longitude. No interpretation. |
| `vargas.py` | no | Pure divisional-chart (Shodasavarga) sign transformations from a longitude. Documented Parashari rules; no interpretation. |
| `aspects.py` | no | Pure graha drishti (planetary aspects): whole-sign 7th aspect + Mars/Jupiter/Saturn special aspects. Documented Parashari rules; no interpretation. |
| `dignities.py` | no | Pure classical dignities (exalted/debilitated/moolatrikona/own/friend-neutral-enemy sign) + natural/temporal/five-fold relationships. Seven classical grahas only; no interpretation. |
| `ashtakavarga.py` | no | Pure Ashtakavarga bindu tables: each planet's Bhinnashtakavarga (BAV) + the combined Sarvashtakavarga (SAV). Documented BPHS benefic-place tables; no interpretation. |
| `gochara.py` | no | Pure Gochara (transits): transit house from the natal Moon/Lagna + favorable-house verdict, Vedha obstruction, and Ashtakavarga transit strength. Documented classical tables; no interpretation. |
| `shadbala.py` | no | Pure Shadbala (six-fold strength): Sthana, Dig, Kala, Cheshta, Naisargika, Drik sources in virupas per graha. Cheshta uses real speed; Drik/Ayana omitted (honest incomplete total). Seven classical grahas only; no interpretation. |
| `yogas.py` | no | Pure yoga/dosha **pattern** detection: Pancha-Mahapurusha, Gaja-Kesari, Budha-Aditya, Chandra-Mangala, Sunapha/Anapha/Durudhara, Kemadruma, Adhi, Parivartana; Manglik & Kaal-Sarp doshas. Structural presence only — no interpretation; disputed definitions flagged, Raja/Dhana/Neecha-Bhanga/Sade-Sati deferred. |
| `report.py` | no | Pure **composition** of every derived engine into one document. Aggregates each section's own verification status (asserted / pending stage-1 / deferred) verbatim; builds a factual highlights list. Adds no astronomical data and no interpretation. |
| `report_contract.py` | no | Frozen, versioned **schema + validator** for the `full_report` envelope. `validate_report` (never raises), `assert_valid_report`, `schema()`. Pinned to `report.REPORT_VERSION`; structural only — the machine-checkable boundary for Phase 4 / the app / `@astrova/core`. |
| `stage1.py` | no | **Stage‑1 cross‑check harness.** Enumerates 206 machine‑checkable engine claims (165 convention‑flagged, 41 undisputed) read live from the engine tables; `template_bundle()`, `crosscheck()` (never raises, never widens, never self‑certifies), `digest()` staleness pinning. The mechanism that finally lets each "pending stage‑1" flag be resolved against an independent authority. |
| `contract.py` | no | `BirthData`, `StructuredChart`, and all data building blocks. The boundary type. |
| `invariants.py` | no | Property checks every chart must satisfy; rejects bad charts. |
| `bodies.py` | no | Canonical body list + the minimal verification set. |
| `errors.py` | no | Typed exception hierarchy (all hard‑fail). |
| **`engine.py`** | **yes** | **The only importer of `swisseph`.** Real calc, house building, hard‑fail logic. |
| `service.py` | no (calls engine) | Orchestrator: timezone → JD cross‑check → engine → chart. Also hosts the opt-in derived entry points and `full_report` (the composite capstone). |
| `cli.py` / `__main__.py` | no (calls service) | `verify`, `inspect`, `dasha`, `varga`, `aspects`, `dignities`, `ashtakavarga`, `gochara`, `shadbala`, `yogas`, and `report` commands. |

Everything in the "no" rows is fully unit‑testable **without** installing Swiss
Ephemeris.

## 3. Requirements

- **Python 3.10+**
- **`pyswisseph`** (`>=2.10.3.2,<3`) — the maintained binding that wraps the
  official Astrodienst Swiss Ephemeris C library. This is the only supported
  astronomical backend.
- **`tzdata`** — required on Windows (and any platform lacking a system IANA
  database) so historical timezone resolution works.

```bash
cd services/ephemeris
pip install -r requirements.txt
```

## 4. Swiss Ephemeris data files (.se1)

In the default **`swieph`** mode the engine requires the official compressed
ephemeris data files and **refuses to run without them** (it will not silently
downgrade to a lower‑precision built‑in model).

You need, at minimum, for the modern era:

| File | Covers | Purpose |
|---|---|---|
| `sepl_18.se1` | 1800 – 2399 CE | Planets (Sun … Pluto) |
| `semo_18.se1` | 1800 – 2399 CE | Moon (also used for the lunar node) |

For births outside 1800–2399, add the adjacent files (`sepl_12.se1`,
`semo_24.se1`, etc.). The files are published by Astrodienst; the canonical
locations are the Astrodienst Swiss Ephemeris FTP area and the official
`aloistr/swisseph` GitHub repository. Verify you are downloading from an
official source.

Point the engine at the folder containing them:

```bat
:: Windows (cmd)
set ASTROVA_EPHE_PATH=C:\astrova\ephe
```
```powershell
# Windows (PowerShell)
$env:ASTROVA_EPHE_PATH = "C:\astrova\ephe"
```
```bash
# macOS / Linux
export ASTROVA_EPHE_PATH=/opt/astrova/ephe
```

`.se1` files are **not** committed to the repo (they are large binaries and are
git‑ignored); each machine/CI provisions its own copy.

## 5. Configuration

All conventions are explicit and travel with every chart (`chart.meta.config`),
so results are fully reproducible. Defaults are Astrova's launch conventions.

| Env var | Default | Allowed |
|---|---|---|
| `ASTROVA_EPHEMERIS_MODE` | `swieph` | `swieph`, `moshier`, `jpl` |
| `ASTROVA_EPHE_PATH` | *(unset)* | folder containing `.se1` files |
| `ASTROVA_AYANAMSHA` | `lahiri` | `lahiri`, `raman`, `krishnamurti`, `fagan_bradley`, `true_chitra` |
| `ASTROVA_NODE_TYPE` | `mean` | `mean`, `true` |
| `ASTROVA_HOUSE_SYSTEM` | `whole_sign` | `whole_sign`, `equal`, `placidus`, `koch`, `regiomontanus`, `campanus`, `porphyry`, `sripati` |

Conventions at launch: **sidereal zodiac, Lahiri (Chitrapaksha) ayanamsha, Mean
Node for Rahu (Ketu = Rahu + 180°), Whole‑Sign houses.** See `.env.example`.

### Using a `.env` file

Rather than exporting variables in every shell, drop them in a `.env` file. The
command‑line tools (`verify`, `inspect`, `generate_fixtures`) auto‑load it at
startup; `verify` prints which file it loaded so there is never any ambiguity
about where a value came from. Copy `.env.example` to `.env` and edit:

```dotenv
ASTROVA_EPHEMERIS_MODE=swieph
ASTROVA_EPHE_PATH="C:\Users\You\astrova\ephe"
ASTROVA_AYANAMSHA=lahiri
ASTROVA_NODE_TYPE=mean
ASTROVA_HOUSE_SYSTEM=whole_sign
```

Notes:

- **Search order** (first hit wins): `$ASTROVA_ENV_FILE` (explicit override) →
  `./.env` (current directory) → `services/ephemeris/.env`.
- **Precedence:** a variable already set in the real environment **wins** over
  the file — `.env` never clobbers an explicit `export`/`set`. This keeps CI and
  one‑off overrides authoritative.
- **Windows paths are safe:** surrounding quotes are stripped and backslashes are
  preserved verbatim, so `ASTROVA_EPHE_PATH="C:\Users\You\astrova\ephe"` loads
  exactly as written. A leading `export ` and `#` comment lines are ignored.
- **The `.env` is optional** and never committed — only `.env.example` is. The
  pure config layer (`config.py`) still reads *only* the process environment; the
  loader is a thin convenience wired into the CLI entry points, not the library.

### Ephemeris modes

- **`swieph`** — official `.se1` files. Highest precision. **Production mode.**
  Requires `ASTROVA_EPHE_PATH`.
- **`moshier`** — Swiss Ephemeris' built‑in analytic model. **No data files**,
  lower precision. Intended only as a dependency‑free smoke test, and it is
  explicit — the engine records `moshier` in `chart.meta.ephemeris_actually_used`
  so it can never masquerade as `swieph`.
- **`jpl`** — JPL DE ephemeris file. Requires the JPL file and
  `ASTROVA_EPHE_PATH`.

## 6. Running

All commands are run from `services/ephemeris/`. Each has an equivalent form as
a module (`python -m astrova_ephemeris …`) and, once installed, as a console
script (`astrova-verify`, `astrova-inspect`).

### Verify the engine (real Swiss Ephemeris smoke test)

If you keep a `.env` (see above), just run the script — it loads `.env` and
prints the path it used. Otherwise set `ASTROVA_EPHE_PATH` in the shell first:

```bat
:: Windows — .env present:
python scripts\verify_engine.py
:: Windows — or set it inline (overrides .env):
set ASTROVA_EPHE_PATH=C:\astrova\ephe
python scripts\verify_engine.py
```
```bash
# macOS / Linux
export ASTROVA_EPHE_PATH=/opt/astrova/ephe
python scripts/verify_engine.py
```

Computes the minimal required set — **Sun, Moon, Mars, Jupiter, Saturn, Rahu,
Ketu, Ascendant, Houses** — prints versions/JD/ayanamsha, and prints
`ENGINE VERIFIED` **only** after a genuine calculation in the configured mode
passes all invariants. A green exit here is the *only* signal that the astronomy
engine works.

Dependency‑free smoke test (lower precision, explicit):

```bat
set ASTROVA_EPHEMERIS_MODE=moshier
python scripts\verify_engine.py
```

**Exit codes:** `0` success · `2` pyswisseph missing · `3` data files missing ·
`4` silent Moshier fallback detected · `5` calculation/invariant failure.

### Inspect any chart (debug mode)

```bash
python scripts/inspect_chart.py --date 1990-01-01 --time 12:00 \
    --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi" --json
```

Dumps the whole deterministic pipeline: local input → timezone resolution → UTC
→ Julian Day (engine + cross‑check) → config/ayanamsha → Lagna → planets →
houses. Hard‑fails (exit `1`) if Swiss Ephemeris or data files are unavailable.
`--fold 0|1` selects which side of an ambiguous DST "fall‑back" local time to use.

### Print the Vimshottari dasha timeline

```bash
python scripts/dasha_timeline.py --date 1990-01-01 --time 12:00 \
    --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi" --levels 3
```

Runs the real engine for the Moon's sidereal longitude, then prints the
Vimshottari Mahadasha → Antardasha → Pratyantardasha timeline plus the period
active today (or on `--at YYYY-MM-DD`). `--levels {1,2,3}` controls depth and
`--json` emits the full `StructuredChart` (now including a `dashas` block). Like
`inspect`, it **hard‑fails** (exit `1`) rather than guess a Moon position if
Swiss Ephemeris is unavailable. Equivalent forms:
`python -m astrova_ephemeris dasha …` and the installed `astrova-dasha`.

### Print divisional charts (Shodasavarga)

```bash
python scripts/varga_chart.py --date 1990-01-01 --time 12:00 \
    --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi" --varga D9
```

Runs the real engine, then maps the Lagna and every planet into a divisional
chart. `--varga {D1…D60}` selects one chart (default **D9 Navamsa**) and prints
it beside the Rashi (D1); `--all` prints all sixteen Shodasavarga signs for every
body as a grid of sign numbers; `--json` emits machine‑readable placements. Like
the others it **hard‑fails** (exit `1`) if Swiss Ephemeris is unavailable — every
varga sign is derived from a *real* longitude, never guessed. Equivalent forms:
`python -m astrova_ephemeris varga …` and the installed `astrova-varga`.

> Divisional‑chart **sign** rules are documented Parashari algorithms; the engine
> does not self‑certify them. Treat varga output as *pending stage‑1 cross‑check*
> against trusted Jyotish software before production trust (see §10).

### Print planetary aspects (graha drishti)

```bash
python scripts/aspects_chart.py --date 1990-01-01 --time 12:00 \
    --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"
```

Runs the real engine, then computes the whole‑sign **graha drishti**: for each
graha, which signs/houses it aspects and which bodies sit there, followed by the
directed body‑to‑body aspect list (with `[mutual]` flags). `--nodes
{seventh_only,five_seven_nine,none}` selects the disputed Rahu/Ketu convention
(default `seventh_only`); `--json` emits machine‑readable output. Like the others
it **hard‑fails** (exit `1`) if Swiss Ephemeris is unavailable — every sign is
derived from a *real* longitude. Equivalent forms:
`python -m astrova_ephemeris aspects …` and the installed `astrova-aspects`.

> The Mars/Jupiter/Saturn special aspects and the universal 7th aspect are
> **undisputed** classical rules; the **nodal** aspect convention is disputed and
> **flagged for expert review** (see §11).

### Print planetary dignities & relationships

```bash
python scripts/dignities_chart.py --date 1990-01-01 --time 12:00 \
    --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"
```

Runs the real engine, then reports each classical graha's **dignity** in its sign
(exalted / debilitated / moolatrikona / own / friendly / neutral / inimical) and
the directed five‑fold **relationship** matrix (panchadha maitri) among them.
`--json` emits machine‑readable output. Rahu/Ketu are listed as *excluded*
(disputed), never fabricated. Like the others it **hard‑fails** (exit `1`) if
Swiss Ephemeris is unavailable — every sign is derived from a *real* longitude.
Equivalent forms: `python -m astrova_ephemeris dignities …` and the installed
`astrova-dignities`.

> Exaltation/debilitation/own/moolatrikona **signs** are undisputed classical
> rules (asserted at import); the moolatrikona **degree boundaries** (notably
> Mercury's) and any **nodal** handling are **flagged for expert review** (see
> §12).

### Print the Ashtakavarga bindu tables

```bash
python scripts/ashtakavarga_chart.py --date 1990-01-01 --time 12:00 \
    --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"
```

Runs the real engine, then prints a grid of **bindus** (benefic points) per rashi:
one **Bhinnashtakavarga (BAV)** row for each of the seven classical grahas plus
the combined **Sarvashtakavarga (SAV)** row. `--json` emits machine‑readable
output. Ashtakavarga needs all seven classical grahas **plus** the Lagna; if any
is somehow absent the service **refuses to fabricate** one and the command
hard‑fails instead. Like the others it **hard‑fails** (exit `1`) if Swiss
Ephemeris is unavailable — every contributor's sign is derived from a *real*
longitude. Equivalent forms: `python -m astrova_ephemeris ashtakavarga …` and the
installed `astrova-ashtakavarga`.

> The per‑planet column totals (Sun 48, Moon 49, Mars 39, Mercury 54, Jupiter 56,
> Venus 52, Saturn 39 → **337** across the zodiac) are a universally cited
> invariant and are **asserted at import**. The individual **benefic‑place cells**
> are the standard BPHS tables but remain **pending stage‑1 independent
> cross‑check** before production trust (see §13). Trikona/Ekadhipatya *shodhana*,
> Shodhya Pinda and the Kakshya subdivision are **out of scope** here.

### Print the Gochara (transit) report

```bash
python scripts/gochara_chart.py --date 1990-01-01 --time 12:00 \
    --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"
    # transit moment defaults to *now*; override with --transit-date/--transit-time/--transit-tz
```

Computes **two** real charts — the natal chart (the reference) and the transit
moment — then prints, for each transiting graha, its **transit sign**, its
**house from the natal Moon** (or Lagna, via `--reference ascendant`), the
classical **favorable/unfavorable** verdict, its **Ashtakavarga transit
strength** (bindus the transited sign holds in that planet's own natal BAV), and
whether the result is **obstructed by Vedha**. Rahu/Ketu get a transit house but
**no verdict** (disputed). Toggle the disputed pieces off with `--no-vedha` /
`--no-ashtakavarga`; `--json` emits machine‑readable output. Like the others it
**hard‑fails** (exit `1`) if Swiss Ephemeris is unavailable, and — with
Ashtakavarga enabled — if the natal chart is missing any classical graha (it
**refuses to fabricate** one). Equivalent forms: `python -m astrova_ephemeris
gochara …` and the installed `astrova-gochara`.

> The **transit‑house count** (inclusive whole‑sign from the reference) is
> undisputed and asserted at import. The **favorable‑houses‑from‑Moon** table and
> especially the **Vedha (obstruction)** table are standard classical tables
> reproduced from documented sources and remain **pending stage‑1 independent
> cross‑check** before production trust (see §14). The Ashtakavarga transit‑
> strength *threshold* and the *Kakshya* subdivision are convention‑dependent
> (raw bindu count is exact; the classification is flagged); Kakshya is out of
> scope.

### Print the Shadbala (six-fold strength) report

```bash
python scripts/shadbala_chart.py --date 1990-01-01 --time 12:00 \
    --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"
```

Prints, for each of the seven classical grahas, its strength from the six
sources — **Sthana** (positional), **Dig** (directional), **Kala** (temporal),
**Cheshta** (motional), **Naisargika** (natural), **Drik** (aspectual) — in
**virupas** (60 virupa = 1 rupa), plus a per‑graha **total** and a strength
**ranking**. Cheshta consumes the graha's **real daily speed** from the
calculated chart; `--json` emits the full per‑source breakdown. It **hard‑fails**
(exit `1`) if Swiss Ephemeris is unavailable, if the Sun or Moon is missing, or
if any present graha lacks a house placement — it **refuses to fabricate** a
position, speed or house. Equivalent forms: `python -m astrova_ephemeris
shadbala …` and the installed `astrova-shadbala`.

> **Every total is deliberately reported `complete: false`.** **Drik bala**
> (needs the aspect‑strength model) and **Ayana bala** (needs declination, which
> the chart contract does not carry) are **omitted, not faked**, and **Sun/Moon
> Cheshta** is left `None` rather than guessed. The **Naisargika** constants,
> **Kendradi** (60/30/15), **Dig** strong‑house cusps and **Uccha** (linear
> 0→60) are undisputed and **asserted at import**. The **Saptavargaja** dignity
> scale, the **ojhayugma**/**drekkana** sub‑balas, the **Kala** sub‑balas
> (paksha/nathonnatha/tribhaga/vara/hora) and the direct‑motion **Cheshta**
> scaling are standard Parashari conventions reproduced from documented sources
> and remain **pending stage‑1 independent cross‑check** before production trust
> (see §15). Rahu/Ketu are **out of scope** (no classical Shadbala).

### Print the Yogas & Doshas (pattern detection) report

```bash
python scripts/yogas_chart.py --date 1990-01-01 --time 12:00 \
    --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"
```

Detects the **structural presence** of named classical combinations —
**Pancha‑Mahapurusha** (Ruchaka/Bhadra/Hamsa/Malavya/Sasa), **Gaja‑Kesari**,
**Budha‑Aditya**, **Chandra‑Mangala**, **Sunapha/Anapha/Durudhara**,
**Kemadruma**, **Adhi**, **Parivartana**, and the **Manglik** (Kuja) and
**Kaal‑Sarp** doshas. It reports **geometry only — never interpretation** (what a
pattern *means* is the reviewed rule/AI layer). Manglik is reported
**per reference** (lagna/moon/venus) so the genuine inter‑source disagreement is
visible; `--mangal-no-second` drops the disputed 2nd house, `--include-nodes`
counts Rahu/Ketu in the Moon‑based yogas (default off), and `--json` emits the
full payload. It **hard‑fails** (exit `1`) if Swiss Ephemeris is unavailable, if
the Moon is missing, or if any present Mahapurusha graha lacks a house — it
**refuses to fabricate** either. A yoga whose required graha is absent is
reported as `present: null` with a reason, **never silently false**. Equivalent
forms: `python -m astrova_ephemeris yogas …` and the installed `astrova-yogas`.

> **Three honest tiers (see §16 and `yogas.conventions()`).** The **undisputed**
> tier — the kendra houses (1/4/7/10), the Pancha‑Mahapurusha planet→yoga map,
> and sign lordship (derived from `vedic_math.RASHIS`, the single source of
> truth) — is **asserted at import**. The **convention‑flagged** tier — the
> Manglik house set and reference body, node inclusion in the Moon‑based yogas,
> Kaal‑Sarp validity, Budha‑Aditya combustion, and Adhi strictness — is
> reproduced from documented classical sources and remains **pending stage‑1
> independent cross‑check** before production trust. The **deferred** tier —
> Raja yogas, Dhana yogas, Neecha‑Bhanga Raja Yoga, and Sade Sati (a transit
> phenomenon) — is **never fabricated**. No detector is LLM‑derived.


### Print the composite natal report (the capstone)

```bash
python scripts/report_chart.py --date 1990-01-01 --time 12:00 \
    --lat 28.6139 --lon 77.2090 --tz Asia/Kolkata --place "New Delhi"
```

Runs **every applicable engine above** (vargas, aspects, dignities,
ashtakavarga, shadbala, yogas, and — with `--with-transits` — gochara) over
**one** chart and emits a single structured document plus an aggregated
integrity block. This is **pure composition**: it adds **no astronomical data
and no interpretation**; each section is produced by an already‑built,
separately‑verified engine and keeps its **own** verification status. The
default output is a human‑readable **summary** (highlights + section
availability + integrity status); `--json` emits the **full structured
document** — exactly what the reviewed rule/AI layer (Phase 4) consumes. Select a
subset with `--sections vargas,yogas`, a varga subset with `--vargas D1,D9`, and
pass through the same disputed‑convention switches as the individual commands
(`--node-aspects`, `--mangal-no-second`, `--include-nodes`,
`--gochara-reference`). Add `--validate` to check the composed document against
the frozen envelope contract (`report_contract`, §17) before emitting — exit `3`
on any violation. It **hard‑fails** (exit `1`) if Swiss Ephemeris is
unavailable; a section whose engine cannot compute for this chart (e.g.
Ashtakavarga on a chart missing a graha, or gochara without `--with-transits`)
is reported as `available: false` with a reason — **never fabricated** — and
does **not** abort the rest. Equivalent forms: `python -m astrova_ephemeris
report …` and the installed `astrova-report`.

> **Honest aggregation (see §17 and `report.conventions()`).** The composite
> never launders a flagged section into looking settled: it recognizes **every**
> engine's "not‑yet‑production‑trusted" phrasing (both "stage‑1 cross‑check" and
> "expert confirmation before production trust") and surfaces the per‑section
> verification text verbatim. In the project's current state **all** derived
> layers are flagged **pending stage‑1 independent cross‑check**, and every
> engine's **deferred** items are flattened into one list — so the report's
> integrity block is a faithful mirror of its parts, adding no new claims.


### Run the tests

```bash
python tests/run_tests.py          # add -v for per‑test output
```

The swisseph‑free suites (config, contract, julian, timezone, vedic_math,
invariants) run anywhere. The golden regression suite runs only when pyswisseph
**and** frozen golden fixtures are present; otherwise it is reported as
**SKIPPED**, never as passed.

## 7. Verification strategy (two stages)

1. **Independent validation** — confirm computed values against an authoritative
   external reference (JPL Horizons, a published ephemeris, or trusted Jyotish
   software), covering boundary cases (DST edges, the date line, leap day,
   historical dates, high latitudes).
2. **Frozen golden regression** — freeze verified values as fixtures with numeric
   tolerances and assert against them forever. **Tolerances are a ceiling and are
   never widened just to make a test pass.**

The fixture workflow, statuses, and tolerances are documented in
[`fixtures/README.md`](fixtures/README.md). Reference values are **never
fabricated** and an **LLM is never used as an astronomical reference**.

### The stage‑1 cross‑check harness (`stage1.py`)

Single‑source recall is **not** verification. Every derived engine flags its
convention‑dependent tables and algorithms as *pending stage‑1 independent
cross‑check*. `stage1.py` turns that flag into an auditable, re‑runnable step: it
enumerates **206 machine‑checkable claims** (165 **convention‑flagged**, 41
**undisputed**) read **live** from the engine tables — ashtakavarga (58),
vargas (80), dignities (35), gochara (23), shadbala (5) and yogas (5) — so the
worksheet can never silently drift from the code it audits. Only the
convention‑flagged claims gate production trust; the undisputed ones (asserted at
import) are enumerated for audit completeness.

The harness is built so it can **never certify itself**:

- The engine's own value is quarantined in a `_engine_value_reference_only`
  field labelled `_DO_NOT_COPY`; the checker ignores it. You must fill each
  `value` from an **independent** authority.
- A value that matches but cites **no source** is reported `UNSOURCED`, not
  `VERIFIED` — a match alone is not proof.
- Each worksheet is pinned to an engine `digest()`. Edit a table later and any
  prior verification is marked **stale** and stops counting.
- `crosscheck()` deliberately takes **no tolerance argument** — numeric claims
  compare exactly (float epsilon only), so a genuine convention divergence
  surfaces as a `MISMATCH` to resolve **by hand, never by widening a tolerance**.

Run it with `scripts/stage1_crosscheck.py`:

```bash
# 1. Emit a blank worksheet (one entry per claim, value: null, pinned to the engine)
python scripts/stage1_crosscheck.py --emit-template

# 2. Fill each `value` from trusted Jyotish software / a published BPHS edition
#    and cite `source`; then cross-check it against the live engine:
python scripts/stage1_crosscheck.py fixtures/stage1/reference.template.json
python scripts/stage1_crosscheck.py my_worksheet.json --require-complete
```

Exit codes: `0` no mismatches (with `--require-complete`, also every flagged
claim independently verified and not stale); `2` usage / unreadable / bad JSON;
`3` at least one `MISMATCH` (engine and reference disagree); `4`
`--require-complete` but flagged claims remain pending/unsourced, or the bundle
is stale.

### Promoting position fixtures (`promote_fixtures.py`)

The stage‑2 counterpart for the core position fixtures automates **only** the
`generated/` → `golden/` compare‑and‑promote step against an independent
reference — it never generates values and never invents a reference:

```bash
# Emit a blank position-reference worksheet from the generated fixtures:
python scripts/promote_fixtures.py --emit-template
# Fill each field from JPL Horizons / a published ephemeris, cite the source, then:
python scripts/promote_fixtures.py my_reference.json          # promotes those that pass
python scripts/promote_fixtures.py my_reference.json --dry-run
```

Tolerances are read **only** from each fixture's own `tolerances` block (there is
no flag to widen them); a fixture is promoted only if it cites a source **and**
every required field is present and within tolerance, and discrete fields
(rashi/nakshatra/pada/utc) must match exactly. Exit codes: `0` OK; `2` usage /
unreadable; `3` at least one field **outside** tolerance (resolve by hand). Both
tools are pure and offline — no Swiss Ephemeris, no network.

## 8. Hard‑fail guarantees

The engine raises (never returns fake data) when:

- `pyswisseph` is not importable → `SwissEphemerisUnavailableError`
- `.se1` files are missing in `swieph`/`jpl` mode → `EphemerisDataMissingError`
- Swiss Ephemeris silently used Moshier while `swieph` was requested →
  `SilentFallbackDetectedError`
- Swiss Ephemeris returns an error flag → `EphemerisCalculationError`
- A built chart violates its own invariants → `ChartValidationError`

Invariants enforced on every chart include: all longitudes in `[0, 360)`; sign
`1..12` consistent with longitude; nakshatra `1..27`; pada `1..4`; Ketu exactly
opposite Rahu; exactly 12 houses numbered `1..12`; engine Julian Day matches the
independent cross‑check; the ephemeris actually used matches the configured mode
(no silent fallback); ayanamsha within a plausible range.

## 9. Vimshottari dasha (derived timeline)

`dasha.py` turns one engine output — the Moon's sidereal longitude at birth —
into the Vimshottari planetary‑period timeline. It is **pure arithmetic with no
Swiss Ephemeris dependency** (fully offline‑testable, like `vedic_math.py`) and
computes *when* each period runs, never what it "means" — interpretation belongs
to the reviewed rule engine and AI layer, never here.

Conventions (fixed, and echoed in `dasha.conventions()` so a timeline is always
reproducible and never silently changed):

| Aspect | Value |
|---|---|
| System | Vimshottari, 120‑year cycle |
| Lord order | Ketu · Venus · Sun · Moon · Mars · Rahu · Jupiter · Saturn · Mercury |
| Period years | 7 · 20 · 6 · 10 · 7 · 18 · 16 · 19 · 17  (sum = 120) |
| Starting Mahadasha | lord of the Moon's **janma nakshatra** |
| Balance at birth | fraction of the nakshatra already traversed × starting lord's years is treated as **already elapsed** |
| Sub‑period length | `parent_years × sub_lord_years / 120`, sub‑lords starting from the parent's own lord |
| Year length | `365.25` days/year (Julian) by default; configurable (`year_days=`) for the 360‑day *savana* convention |

The lord order and the 27 nakshatra lords are the **same list** — the module
asserts this equivalence against `vedic_math.NAKSHATRAS` at import, so the two
can never drift apart. Nesting is exact: each period's children tile it with no
gaps or overlaps, and `find_active(tree, when)` returns the Maha/Antar/Pratyantar
active at any instant plus the time remaining in each.

Example (verified reference chart — New Delhi 1990‑01‑01 12:00 IST, Moon
306.465258° → Dhanishta pada 4): starting Mahadasha **Mars** with ~38.6 days of
balance remaining at birth, then Rahu (1990–2008), Jupiter (2008–2024), Saturn
(2024–2043), … summing to exactly 120 years.

## 10. Divisional charts (Vargas)

`vargas.py` maps a sidereal longitude into the **Shodasavarga** — the classical
set of sixteen divisional charts. Each varga subdivides every 30° sign into *N*
parts and assigns each part a sign by a fixed Parashari rule. Like `dasha.py`
this is **pure arithmetic with no Swiss Ephemeris dependency** and computes only
*where* a body falls, never what it "means".

| Varga | Parts | Signifies (traditional) |
|---|---|---|
| D1 Rashi | 1 | body, overall life |
| D2 Hora | 2 | wealth, resources |
| D3 Drekkana | 3 | siblings, courage |
| D4 Chaturthamsha | 4 | fortune, property, home |
| D7 Saptamsha | 7 | children, progeny |
| D9 Navamsa | 9 | spouse, dharma, overall strength |
| D10 Dashamsha | 10 | career, profession, status |
| D12 Dwadashamsha | 12 | parents, ancestry |
| D16 Shodashamsha | 16 | vehicles, comforts, luxuries |
| D20 Vimshamsha | 20 | spiritual practice, worship |
| D24 Chaturvimshamsha | 24 | education, learning |
| D27 Bhamsha | 27 | strengths and weaknesses |
| D30 Trimshamsha | 30 | misfortunes, adversity |
| D40 Khavedamsha | 40 | maternal legacy |
| D45 Akshavedamsha | 45 | paternal legacy, character |
| D60 Shashtiamsha | 60 | overall, karmic/past-life |

Two internal consistency checks guard the implementation: **D1** must be the
identity onto the natal sign, and **D9 (Navamsa)** must equal its well-known
global closed form `floor(longitude / 3°20′) mod 12` — verified equal to the
modality construction over the whole zodiac. Every rule is also asserted to
produce a valid sign, with correct division boundaries, in `tests/test_vargas.py`
(56 offline tests).

> **Verification status — the same discipline as the numeric engine.** These are
> *documented* algorithms; the code does **not** self-certify their output. A few
> vargas have genuine inter-source convention differences (notably the starting
> signs of D16/D20/D24/D40/D45 and the exact D60 mapping). Before any varga
> **sign** is trusted in production it must pass **stage-1 independent
> cross-check** against trusted Jyotish software configured with Astrova's
> conventions — exactly what the ephemeris fixtures require. Reference values are
> **never fabricated** and an **LLM is never used as a reference**.
> `vargas.conventions()` carries this caveat with every result.

## 11. Planetary aspects (graha drishti)

`aspects.py` computes **graha drishti** — the Vedic planetary aspects. Unlike
Western degree‑and‑orb aspects, classical graha drishti is **whole‑sign**: a
planet aspects an entire sign (and every body in it), so this is pure integer
geometry on sign indices with **no Swiss Ephemeris dependency** (offline‑testable
like `vargas.py`). Counting is inclusive — the planet's own sign is the 1st.

| Graha | Aspects (Nth sign from itself) | Status |
|---|---|---|
| Sun, Moon, Mercury, Venus | 7th | undisputed |
| Mars | 4th, 7th, 8th | undisputed |
| Jupiter | 5th, 7th, 9th | undisputed |
| Saturn | 3rd, 7th, 10th | undisputed |
| Rahu, Ketu | **configurable** — default 7th only; or 5th/7th/9th; or none | **disputed** |

The undisputed rules (the universal 7th aspect and the Mars/Jupiter/Saturn
special aspects) are asserted at import so an accidental edit can never silently
change them. Graha drishti is generally **asymmetric** (Saturn's 10th aspect is
one‑way); a mutual 7th aspect appears as two reciprocal edges. The ascendant is a
valid aspect *target* (a planet can aspect the Lagna) but casts nothing itself.

Service entry point (opt‑in, not attached to `StructuredChart`):
`service.planetary_aspects(chart, node_aspects=…)` → `{conventions, positions,
aspects:[{from,to,nth,special}], signs_aspected, houses_aspected}`.

> **Verification status.** The nodal (Rahu/Ketu) aspect convention is genuinely
> disputed across sources — this module does **not** silently pick a side. The
> convention is an explicit parameter, it travels with every result via
> `aspects.conventions()`, and it is **flagged for expert review** before
> production trust. This module computes **whole‑sign** graha drishti only;
> degree‑based drishti‑bala (Sripati "virupa" aspect *strengths*) is a separate
> Shadbala module, not computed here. Interpretation ("what an aspect means") is
> out of scope — it belongs to the reviewed rule engine and AI layer.

## 12. Planetary dignities & relationships

`dignities.py` encodes the classical **dignity** of each graha in a sign and the
**relationships** between grahas — the standard inputs to strength (bala) and to
interpretation. Like `vargas.py`/`aspects.py` it is **pure degree/sign arithmetic
with no Swiss Ephemeris dependency** (offline‑testable). It is restricted to the
**seven classical grahas** (Sun … Saturn); Rahu/Ketu are excluded on purpose (see
below).

A single planet's **sign dignity** is resolved by a fixed precedence — exalted →
debilitated → moolatrikona → own sign (swakshetra) → friendly / neutral / inimical
sign (by the planet's *natural* relation to the sign's lord):

| Graha | Exalts in (deep°) | Debilitated in | Own sign(s) | Moolatrikona |
|---|---|---|---|---|
| Sun | Aries (10°) | Libra | Leo | Leo 0–20° |
| Moon | Taurus (3°) | Scorpio | Cancer | Taurus 3–30° |
| Mars | Capricorn (28°) | Cancer | Aries, Scorpio | Aries 0–12° |
| Mercury | Virgo (15°) | Pisces | Gemini, Virgo | Virgo 15–20° |
| Jupiter | Cancer (5°) | Capricorn | Sagittarius, Pisces | Sagittarius 0–10° |
| Venus | Pisces (27°) | Virgo | Taurus, Libra | Libra 0–15° |
| Saturn | Libra (20°) | Aries | Capricorn, Aquarius | Aquarius 0–20° |

Two **relationship** layers are computed and combined:

- **Natural (naisargika)** — the permanent friend / neutral / enemy scheme. It is
  **directed** (asymmetric): the Moon treats Mercury as a friend, but Mercury
  treats the Moon as an enemy.
- **Temporal (tatkalika)** — from the two planets' current signs: a planet in the
  2/3/4/10/11/12 from another is its temporary friend, in the 1/5/6/7/8/9 its
  temporary enemy.
- **Five‑fold compound (panchadha maitri)** — natural (+1/0/−1) plus temporal
  (+1/−1) gives great‑friend, friend, neutral, enemy, or great‑enemy.

Own signs are **derived** from `vedic_math.RASHIS` lordships (one source of truth)
and, together with the exaltation/debilitation signs & deep degrees and the
moolatrikona signs, are asserted at import so an accidental edit cannot silently
change a classical rule. Service entry point (opt‑in, not attached to
`StructuredChart`): `service.planetary_dignities(chart)` → `{conventions,
dignities:{graha:{…}}, compound_relationships:[…], excluded:{bodies,reason}}`.

> **Verification status.** Exaltation/debilitation signs & deep degrees, own
> signs, and moolatrikona **signs** are undisputed classical (BPHS) values. The
> moolatrikona **degree boundaries** vary slightly between sources (notably
> Mercury's start, 15° vs 16°), and the natural‑relationship table is the standard
> published scheme (an alternative moolatrikona‑lord derivation can yield minor
> variants) — these are **flagged for expert review** in `dignities.conventions()`.
> **Rahu/Ketu dignities are genuinely disputed and out of scope:** the module
> refuses to fabricate one (passing a node raises), and the service reports nodes
> under `excluded`. Interpretation ("what a dignity means for the person") is out
> of scope — it belongs to the reviewed rule engine and AI layer.

## 13. Ashtakavarga (bindu tables)

`ashtakavarga.py` builds the **Ashtakavarga** ("eight‑fold division") bindu
tables — a scoring of every rashi by how many benefic points it collects. Pure
integer arithmetic on 0‑based sign indices; no astronomy, no Swiss Ephemeris,
fully offline‑testable. It computes the tallies only — **not** interpretation.

For each of the seven classical planets a **Bhinnashtakavarga (BAV)** is built:
eight **contributors** — the seven planets **plus the Lagna** — each donate a
bindu to the signs that fall in their own *benefic places*, counted inclusively
from where that contributor sits (a contributor's own sign is the 1st; benefic
house `h` lands in sign `(contributor_sign + h − 1) mod 12`). Summing the seven
planetary BAVs sign‑by‑sign gives the **Sarvashtakavarga (SAV)**.

| Planet | BAV total | | Planet | BAV total |
|---|---|---|---|---|
| Sun | 48 | | Jupiter | 56 |
| Moon | 49 | | Venus | 52 |
| Mars | 39 | | Saturn | 39 |
| Mercury | 54 | | **SAV (all seven)** | **337** |

Service entry point (opt‑in, not attached to `StructuredChart`):
`service.ashtakavarga_charts(chart)` → `{conventions, positions:{contributor:
sign# 1..12}, bhinna:{graha:{bindus:[12], total}}, sarva:{bindus:[12],
total:337}}`. The `bindus` arrays are 0‑based by sign (index 0 = Aries). It needs
all seven classical grahas **plus** the Lagna; if the chart is missing any
classical graha it **hard‑fails** (raises) rather than fabricating a position —
Rahu/Ketu are not contributors and are ignored.

> **Verification status.** The per‑planet column totals (48/49/39/54/56/52/39 →
> **337**) are a universally cited invariant of the classical (BPHS) system and
> are **asserted at import**, so a mistyped benefic table cannot load silently.
> The individual **benefic‑place cells** are the standard BPHS tables reproduced
> from documented sources and — per Astrova's rule that *single‑source recall is
> not verification* — remain **pending stage‑1 independent cross‑check** against
> trusted Jyotish software before production trust (the totals invariant catches
> gross errors but not a benefic place swapped within a planet's own table). The
> **reductions/refinements** — Trikona & Ekadhipatya *shodhana*, Shodhya Pinda,
> and the Kakshya (sign‑eighth) subdivision — are deliberately **out of scope**
> and must not be faked. Interpretation is out of scope.

## 14. Gochara (transits)

`gochara.py` computes **Gochara** — how the *currently transiting* planets affect
a native, judged by the house each occupies counted from a reference sign
(classically the natal **Moon** / Chandra Lagna; the Lagna is an alternative).
Pure whole‑sign integer geometry plus documented classical verdict tables; no
astronomy, no Swiss Ephemeris, fully offline‑testable. It reports transit
*positions and classical verdicts* only — **not** interpretation.

It computes four things:

1. **Transit house** — the inclusive whole‑sign house `(transit − reference) mod
   12 + 1` of any body from the reference sign (undisputed; asserted at import).
2. **Favorable‑house verdict** — the standard "good houses from the Moon" table
   per planet (Sun 3/6/10/11, Moon 1/3/6/7/10/11, Mars 3/6/11, Mercury
   2/4/6/8/10/11, Jupiter 2/5/7/9/11, Venus 1/2/3/4/5/8/9/11/12, Saturn 3/6/11).
3. **Vedha (obstruction)** — a favorable transit can be cancelled if another
   (non‑excepted) planet sits in the paired *vedha* house; the exception pairs
   Sun↔Saturn and Moon↔Mercury never obstruct each other. Opt‑in and the most
   variable piece across sources.
4. **Ashtakavarga transit strength** — the bindus the transited sign holds in the
   planet's own natal Bhinnashtakavarga (reuses the verified `ashtakavarga`
   engine); `> threshold` (default 4) is strong, `<` weak, `=` neutral.

Service entry point (opt‑in, not attached to `StructuredChart`, and requiring
**two** charts): `service.gochara_transits(natal_chart, transit_chart, *,
reference="moon", use_vedha=True, use_ashtakavarga=True)` →
`{conventions, reference:{kind, sign 1..12}, transits:[{planet, transit_sign
1..12, house_from_reference, favorable, vedha:{…}|None, ashtakavarga:{…}|None}],
nodes:[{planet, transit_sign, house_from_reference}]}`. Vedha applies only when
the reference is the Moon; with `use_ashtakavarga` the **natal** chart must be
complete (all seven classical grahas + Lagna) or the underlying engine
**hard‑fails** rather than fabricating a position. Rahu/Ketu get a transit house
but **no** favorable/unfavorable verdict.

> **Verification status.** The **transit‑house mechanic** (inclusive whole‑sign
> counting) is undisputed and **asserted at import**, and the Vedha table is
> structurally locked to the favorable‑houses table at import so the two can
> never silently drift. But the **favorable‑houses‑from‑Moon** and (especially)
> the **Vedha** tables are standard classical tables reproduced from documented
> sources and — per Astrova's rule that *single‑source recall is not
> verification* — remain **pending stage‑1 independent cross‑check** against
> trusted Jyotish software before production trust. **Rahu/Ketu gochara is
> disputed**: several sources give the nodes no table, so their transit house is
> computed but no verdict is emitted (never fabricated). The Ashtakavarga
> transit‑strength *threshold* is convention‑dependent (the raw bindu count is
> exact; the classification is flagged) and the *Kakshya* subdivision is out of
> scope. Interpretation ("what this transit feels like") belongs to the reviewed
> rule engine and AI layer.

## 15. Shadbala (six-fold strength)

`shadbala.py` computes **Shadbala** — the six sources of planetary strength in
the Parashari system — for the seven classical grahas, in **virupas** (60 virupa
= 1 rupa). It is a pure, offline engine (stdlib only) and, like every derived
layer, is **opt‑in**: it is not attached to `StructuredChart`. The service entry
point is `service.shadbala(chart)` →
`{conventions, time_context:{weekday_lord, hora_lord, is_daytime,
day_night_portion, approximation}, grahas:[{planet, sthana:{total, components,
saptavargaja_detail}, dig_bala, kala:{total, components}, cheshta_bala,
naisargika_bala, drik_bala, total:{total_virupas, total_rupas, sources_included,
sources_omitted, complete}}], ranking, missing, excluded:{bodies, reason}}`.

The six sources:

| Source | What it measures | Status |
|---|---|---|
| **Sthana** (positional) | Uccha + Saptavargaja + Ojhayugma (rashi & navamsa) + Kendradi + Drekkana | Uccha & Kendradi **undisputed**; Saptavargaja scale, ojhayugma, drekkana **flagged** |
| **Dig** (directional) | Angular‑distance strength from the graha's strong‑house cusp | Strong‑house map **undisputed** (asserted at import) |
| **Kala** (temporal) | Paksha + Nathonnatha + Tribhaga + Vara (weekday) + Hora | Lord sequences **undisputed**; sub‑bala weights **flagged** |
| **Cheshta** (motional) | Retrograde/stationary strength from the **real daily speed** | Sun/Moon → `None`; direct‑motion scaling **flagged** |
| **Naisargika** (natural) | Fixed constant per graha (Sun 60 → Saturn 8.57) | **Undisputed** (asserted at import) |
| **Drik** (aspectual) | Net benefic/malefic aspect strength | **Omitted** — not implemented, not faked |

**Integrity posture (why every total is `complete: false`).** Two of the six
sources are deliberately **not fabricated**: **Drik bala** needs the
aspect‑strength model (not yet built) and **Ayana bala** — a Kala sub‑component
in some schemes — needs **declination**, which the chart contract does not
carry. Both are reported as omitted rather than guessed, and **Sun/Moon
Cheshta** is left `None`. The combiner therefore sums only the present sources
and marks `complete: false`, listing `sources_omitted` so nothing is silently
zeroed. **Cheshta consumes the graha's real `speed_longitude`** from the
calculated chart (retrograde → 60; direct motion scaled) — never a placeholder
when the true speed is available.

The service **hard‑fails** (`ValueError`) rather than invent data if the Sun or
Moon is absent, or if any present graha lacks a house placement. Rahu/Ketu are
**out of scope** — classical Shadbala is defined for the seven grahas only — and
are returned under `excluded`.

> **Verification status.** The **Naisargika** constants (60·rank/7), the
> **Kendradi** partition (kendra 60 / panaphara 30 / apoklima 15), the **Dig**
> strong‑house cusps (Jupiter/Mercury 1st, Sun/Mars 10th, Saturn 7th, Moon/Venus
> 4th) and the linear **Uccha** curve (0 at deep debilitation → 60 at deep
> exaltation) are undisputed and **asserted at import**. The **Saptavargaja**
> dignity scale (45/30/30/15/7.5/3.75/0), the **ojhayugma** and **drekkana**
> sub‑balas, and the **Kala** sub‑balas (paksha / nathonnatha / tribhaga / vara /
> hora) plus the direct‑motion **Cheshta** scaling are standard Parashari
> conventions reproduced from documented sources and — per Astrova's rule that
> *single‑source recall is not verification* — remain **pending stage‑1
> independent cross‑check** against trusted Jyotish software before production
> trust. Interpretation ("what a strong Saturn means") belongs to the reviewed
> rule engine and AI layer.

## 16. Yogas & Doshas (pattern detection)

`yogas.py` detects the **structural presence** of named classical combinations
over a natal chart. It answers *"does this chart exhibit Gaja‑Kesari?"* with
geometry — it does **not** interpret what any pattern means for a person. That
interpretation belongs to the reviewed rule engine and the AI layer (Phase 4).
The opt‑in entry point is `service.yogas(chart, *, mangal_include_second=True,
include_nodes_in_moon_yogas=False)`; it is a **pure derivation** from facts
already in the chart (sign placements, whole‑sign houses, and the Rahu/Ketu
longitudes) and adds no astronomical data.

**Detected patterns.** *Yogas* — **Pancha‑Mahapurusha** (Ruchaka/Bhadra/Hamsa/
Malavya/Sasa: an own‑ or exalted non‑luminary graha in a kendra from the Lagna),
**Gaja‑Kesari** (Jupiter in a kendra from the Moon), **Budha‑Aditya** (Sun +
Mercury conjunct), **Chandra‑Mangala** (Moon + Mars conjunct), **Sunapha /
Anapha / Durudhara** (star‑planets in the 2nd / 12th / both from the Moon),
**Kemadruma** (the Moon isolated), **Adhi** (benefics in the 6th/7th/8th from the
Moon), and **Parivartana** (mutual sign exchange between two classical grahas).
*Doshas* — **Manglik / Kuja** (Mars in a Manglik house, reported **per reference**
from lagna/moon/venus) and **Kaal‑Sarp** (all seven classical planets hemmed
within one semicircle of the Rahu‑Ketu axis).

A yoga whose required graha is **absent** is returned as `{"present": null,
"reason": …}` — **never silently `false`** — and absent classical grahas are
listed under `missing`. The service **hard‑fails** (`ValueError`) rather than
invent data if the **Moon** is absent, or if any present Mahapurusha graha lacks
a **house** placement. Rahu/Ketu carry no sign lordship, so they are excluded
from the lordship detector (Parivartana); they are used only as the Kaal‑Sarp
axis and may be optionally counted in the Moon‑based yogas (flagged, default
off).

> **Three honest tiers (see `yogas.conventions()`).** **Undisputed, asserted at
> import:** the kendra houses (1/4/7/10) and the 12‑house partition, the
> Pancha‑Mahapurusha planet→yoga map (exactly the five non‑luminary grahas), and
> sign lordship — derived from `vedic_math.RASHIS` so it can never drift from the
> single source of truth. **Convention‑flagged (computed but pending stage‑1
> independent cross‑check):** the Manglik **house set** (2nd included by default;
> `--mangal-no-second` / `mangal_include_second=False` drops it) and **reference
> body** (all of lagna/moon/venus reported, never collapsed to one verdict),
> **node inclusion** in the Moon‑based yogas, **Kaal‑Sarp** validity (itself
> disputed; the node‑conjunction boundary is flagged), the **Budha‑Aditya**
> combustion caveat, and the **Adhi** strictness (both the all‑three‑houses and
> any‑benefic readings are returned). **Deferred, never fabricated:** **Raja**
> and **Dhana** yogas (need a full house‑lordship‑chain classification whose
> membership varies by source), **Neecha‑Bhanga Raja Yoga** (many competing
> cancellation rules), and **Sade Sati** (a Saturn *transit* phenomenon that
> belongs to the gochara layer, not the natal chart). No detector is LLM‑derived.

## 17. Composite report (the capstone)

`report.py` + `service.full_report(chart, …)` are the deterministic **capstone**:
they run **every applicable engine** (§10–§16, plus §14 gochara when a transit
chart is supplied) over **one** chart and assemble a single structured document.
This is the exact input contract the reviewed rule engine and the AI
interpretation layer (Phase 4) will consume.

The defining property is that it is **pure composition** — it introduces **no
new astronomical data and no interpretation**. `service.full_report` calls
`calculate_chart` (the Swiss Ephemeris pipeline) and the already‑built derived
engines, then `report.py` collects their outputs *and their own verification
status* verbatim. The returned document is:

```
{ report_version, conventions, chart, sections, highlights, verification }
```

- **`sections`** — one entry per requested layer. A layer whose engine cannot
  compute for this chart (e.g. Ashtakavarga on a chart missing a graha, or
  gochara without a transit chart) degrades to `{ "available": false, "reason":
  … }`. It is **never fabricated**, and one section's hard‑fail **does not abort**
  the rest of the report.
- **`highlights`** — a short, factual scan (Lagna, Moon sign/nakshatra, Sun sign,
  birth Mahadasha, strongest graha by Shadbala, yogas/doshas present). Every line
  **restates** something a section already computed; it makes **no claim of its
  own**.
- **`verification`** — the aggregated integrity block. It recognizes **every**
  engine's "not‑yet‑production‑trusted" phrasing (both *stage‑1 cross‑check* and
  *expert confirmation before production trust*) plus any structured
  `convention_flagged` list, so it can **never** launder a flagged section into
  looking settled. It surfaces each section's verification text verbatim, the
  sorted list of sections **pending stage‑1 independent cross‑check**, and the
  flattened list of each engine's **deferred** (never‑computed) items.

> **Honest by construction.** Because the composite only mirrors its parts, its
> integrity is exactly the integrity of the layers beneath it. In the project's
> current state that means **all** derived sections report **pending stage‑1
> independent cross‑check** — the report does not soften that, it advertises it.
> Nothing here is self‑certified and nothing is LLM‑derived.

### The frozen envelope contract (`report_contract.py`)

The `full_report` document is the boundary consumed by the reviewed rule engine,
the AI interpretation layer (Phase 4), the React Native app, and the future
TypeScript `@astrova/core` types. `report_contract.py` **freezes that boundary's
shape** so it cannot drift silently, and gives every consumer a
machine‑checkable definition of "a valid Astrova report":

```python
from astrova_ephemeris import report_contract as rc
violations = rc.validate_report(doc)   # [] == valid; never raises, never mutates
rc.assert_valid_report(doc)            # raises ReportContractError, listing every issue
schema = rc.schema()                   # JSON-serializable description for codegen / docs
```

What it owns, and deliberately does not:

- It validates the **outer envelope** — `report_version`, the composite
  `conventions`, coarse `chart` presence, the polymorphic `sections` wrapper (an
  engine payload carrying its own `conventions`, **or** an honest
  `{ "available": false, "reason": … }`), the `highlights` list, and the whole
  `verification` block.
- It does **not** re‑validate each engine's section payload internals (each
  derived engine owns that via its own `conventions()` and tests) nor the chart
  body (`contract.py` owns that) — duplicating them would create competing
  sources of truth.
- It is **pure stdlib**, side‑effect‑free, and pinned to `report.REPORT_VERSION`
  by an import‑time assert, so the checker can never fall out of step with the
  envelope it describes.

Structural validity says **nothing** about astrological verification: a report
can be perfectly valid against this contract and still carry sections *pending
stage‑1 independent cross‑check* — that status lives in the `verification` block,
not here. The `report` CLI accepts `--validate` to check the composed document
against this contract before emitting (exit 3 on any violation).

## 18. Licensing — read before shipping commercially

> This is important and not legal advice. Confirm current terms and pricing
> directly with Astrodienst and qualified counsel. (The live license page could
> not be retrieved from this build environment.)

Swiss Ephemeris (Astrodienst AG) is **dual‑licensed**, and `pyswisseph` wraps it
under the same terms:

- **GNU AGPL v3** — free of charge, but strongly copyleft. Under the AGPL,
  making the software available to users **over a network** (not just
  distributing binaries) triggers the obligation to offer your application's
  **complete corresponding source code** under the AGPL. For a proprietary,
  closed‑source product this is generally not acceptable.
- **Swiss Ephemeris Professional License** — a paid commercial license from
  Astrodienst that permits use in closed‑source software without the AGPL
  copyleft obligations (historically a one‑time developer fee; confirm current
  pricing).

**Implication for Astrova:** because Astrova is a commercial product and this
service is intended to run as a network backend, you will most likely need the
**Professional License** — or you must release Astrova under the AGPL. The
architecture deliberately quarantines all Swiss Ephemeris usage in `engine.py`
to make this boundary explicit and auditable. The underlying astronomical data
originates from NASA JPL (public domain), but the Astrodienst‑prepared `.se1`
files ship under the Swiss Ephemeris license.

`pyproject.toml` currently declares `AGPL-3.0-or-later` as the inherited license;
update it if you acquire a Professional License.

## 19. Status

- Swiss‑ephemeris‑free layers: **implemented and unit‑tested** (green in CI
  without any native dependency) — config, timezone, julian, vedic_math,
  contract, invariants, the Vimshottari **dasha** engine (36 dedicated offline
  tests), the **vargas** (Shodasavarga) engine (56 dedicated offline tests), the
  **graha drishti** (aspects) engine (40 dedicated offline tests), the
  **dignities & relationships** engine (36 dedicated offline tests), the
  **Ashtakavarga** (bindu) engine (28 dedicated offline tests), the
  **Gochara** (transits) engine (27 dedicated offline tests), the
  **Shadbala** (six‑fold strength) engine (80 dedicated offline tests: 59 pure +
  21 service), the **Yogas & Doshas** (pattern detection) engine (62
  dedicated offline tests: 37 pure + 25 service), the **composite report**
  capstone (60 dedicated offline tests: 38 pure + 22 service), and the composite
  report's frozen **envelope contract** (`report_contract` — 44 dedicated offline
  tests), and the **stage‑1 cross‑check harness** (`stage1` — 28 dedicated
  offline tests); **621 offline tests total, all passing.**
- Engine + service + CLIs: **implemented**, structured for hard‑fail, and
  verified to refuse fake output when the dependency is absent. Eleven commands:
  `verify`, `inspect`, `dasha`, `varga`, `aspects`, `dignities`, `ashtakavarga`,
  `gochara`, `shadbala`, `yogas`, `report` (the last accepts `--validate` to check
  its output against the frozen envelope contract).
- Engine numerical output: **VERIFIED** on 2026‑08‑19 — a real
  `verify_engine.py` run (Swiss Ephemeris 2.10.03, pyswisseph 2.10.3.2) exited
  `0` using genuine `swieph` (no silent Moshier fallback), Julian Day matched the
  independent cross‑check exactly, and all invariants passed.
- Derived layers (dasha, vargas, aspects, dignities, ashtakavarga, gochara,
  shadbala, yogas): **structurally verified offline** (nesting / identity /
  boundary / partition / totals invariants). Varga **sign** rules, the **nodal
  (Rahu/Ketu) aspect** convention, the moolatrikona **degree boundaries** / nodal
  dignity handling, the Ashtakavarga **benefic‑place cells**, the Gochara
  **favorable‑house / Vedha** tables, the Shadbala **convention‑flagged
  sub‑balas** (Saptavargaja scale, ojhayugma/drekkana, the Kala sub‑balas and
  direct‑motion Cheshta scaling), and the Yogas **convention‑flagged
  definitions** (the Manglik house set / reference body, node inclusion in the
  Moon‑based yogas, Kaal‑Sarp validity, and Adhi strictness) remain **pending
  expert / stage‑1 cross‑check** against trusted Jyotish software before
  production trust (see §10, §11, §12, §13, §14, §15, §16). The undisputed
  classical rules (Mars/Jupiter/Saturn special aspects, the universal 7th,
  exaltation/debilitation/own/moolatrikona signs, the 48/49/39/54/56/52/39 → 337
  Ashtakavarga totals, the whole‑sign transit‑house count, the Shadbala
  Naisargika/Kendradi/Dig‑cusp/Uccha rules, and the Yogas kendra houses /
  Pancha‑Mahapurusha map / RASHIS‑derived sign lordship) are asserted at import.
  In Shadbala, **Drik and Ayana bala are omitted (not faked)** so every total is
  honestly reported `complete: false`; in Yogas, **Raja/Dhana yogas,
  Neecha‑Bhanga and Sade Sati are deferred (never fabricated)** and an absent
  graha yields `present: null`, never a false negative.
- Composite **report** capstone (§17): **verified offline** to be pure
  composition — it adds no astronomical data and no interpretation, degrades an
  unavailable section to `available: false` (never fabricated) without aborting
  the rest, and its aggregated integrity block **faithfully mirrors** its parts.
  Because every derived layer is currently flagged, the report correctly reports
  **all** sections **pending stage‑1 independent cross‑check** — it inherits, and
  never softens, the verification posture of the engines beneath it.

- Golden fixtures: **pending** stage‑1 independent verification. Twelve boundary
  fixtures are authored in `fixtures/pending/` (values intentionally `null` until
  generated + cross‑checked against an external authority, then frozen).
- Stage‑1 cross‑check: the **harness now exists** (`stage1.py` + the
  `stage1_crosscheck.py` and `promote_fixtures.py` runners, §7) so every "pending
  stage‑1" flag is now a concrete, re‑runnable audit: **206 claims** (165
  convention‑flagged) enumerated live from the engines, with a blank worksheet an
  expert fills from trusted Jyotish software. What remains is **running** it — a
  human filling those worksheets from an independent authority on a
  Swiss‑Ephemeris‑capable machine. Until that is done and each flagged claim reads
  `VERIFIED`, the derived layers stay **pending stage‑1**; the harness will not,
  and cannot, self‑certify.
