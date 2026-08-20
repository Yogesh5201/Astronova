# Astrova — Data Model

This document describes the concrete data structures that cross Astrova's
internal boundaries: the **input** (`BirthData`), the **structured chart** the
engine produces (`StructuredChart` and its building blocks), and the **composite
report envelope** that `service.full_report` emits and that both
`report_contract.py` (Python) and `@astrova/core` (TypeScript) validate.

Everything here reflects the code as built — the Python dataclasses in
`services/ephemeris/astrova_ephemeris/contract.py` and the report layer in
`report.py` / `report_contract.py`. For *why* these boundaries exist, see
[ARCHITECTURE.md](ARCHITECTURE.md).

## Conventions that apply everywhere

Astrova is **sidereal‑only at launch** (Lahiri / Chitrapaksha ayanamsha by
default). Every structure below is a plain, JSON‑serializable value — dataclasses
expose `to_dict()` and carry no behavior across the boundary. Every field holds a
**calculated fact**, never localized prose and never interpretation; display
names are English identifiers and localization happens in a later layer. Machine
identifiers (e.g. body ids like `"sun"`, `"rahu"`) are stable and are what
downstream code keys on; human‑readable `display`/`name` fields are for
presentation and debugging.

## 1. Input — `BirthData`

The immutable input to a calculation. Latitude/longitude ranges and
`time_accuracy` are validated on construction; an out‑of‑range value raises
`BirthDataError` rather than being silently coerced.

```
BirthData
  year, month, day        int
  hour, minute, second    int
  latitude                float   degrees, +N / −S   (−90 … 90)
  longitude               float   degrees, +E / −W   (−180 … 180)
  iana_timezone           str     e.g. "Asia/Kolkata" (resolved upstream by geocoding)
  time_accuracy           str     "exact" | "approximate" | "unknown"   (default "exact")
  place_label             str?    human-readable, echo/debug only
  fold                    int     DST-ambiguity selector (PEP 495), default 0
```

## 2. Output — `StructuredChart`

The engine's output, and the contract every downstream consumer depends on. A
bare positional chart is valid; `dashas` is optional so the same structure serves
both a quick positional read and a full timeline.

```
StructuredChart
  birth        dict                  BirthData.to_dict() echo
  meta         CalculationMeta       reproducibility + provenance (see §2.5)
  ascendant    Angle                 the Lagna
  midheaven    Angle                 the MC
  planets      PlanetPosition[]      canonical body order (see §3)
  houses       HouseCusp[]           1..12
  dashas       dict?                 serialized Vimshottari timeline, or null
```

### 2.1 `SignPlacement`

```
SignPlacement
  number          int      1..12
  name            str      e.g. "Aries"
  sanskrit        str      e.g. "Mesha"
  lord            str      ruling planet
  degree_in_sign  float    0 … 30
```

### 2.2 `NakshatraPlacement`

```
NakshatraPlacement
  number               int     1..27
  name                 str
  lord                 str     Vimshottari dasha lord of the nakshatra
  deity                str
  symbol               str
  pada                 int     1..4
  degree_in_nakshatra  float
```

### 2.3 `PlanetPosition`

```
PlanetPosition
  body_id             str      stable id (see body catalog, §3)
  display             str      English display name
  sidereal_longitude  float    full internal precision retained
  latitude            float
  distance_au         float
  speed_longitude     float    deg/day; < 0 ⇒ retrograde
  retrograde          bool
  sign                SignPlacement
  nakshatra           NakshatraPlacement
  house               int?     1..12, assigned from the ascendant
```

### 2.4 `Angle` and `HouseCusp`

The ascendant and midheaven are `Angle`s (a longitude with its sign and nakshatra
placement). House cusps carry their own index and the sign they fall in.

```
Angle                              HouseCusp
  sidereal_longitude  float          house               int    1..12
  sign                SignPlacement  sidereal_longitude  float
  nakshatra           NakshatraPlacement   sign_number   int    1..12
```

### 2.5 `CalculationMeta` — reproducibility and provenance

Everything needed to reproduce a chart bit‑for‑bit and to prove *how* it was
computed. The presence of an independent Julian‑day cross‑check value, the exact
Swiss Ephemeris flags, and which ephemeris was *actually* used are part of the
integrity posture: they let verification confirm the engine did what it claimed.

```
CalculationMeta
  config                  dict     CalculationConfig snapshot
  ayanamsha_name          str
  ayanamsha_value_deg     float
  julian_day_ut           float
  julian_day_crosscheck   float    from pure julian.py; must match julian_day_ut
  utc_iso, local_iso      str
  iana_timezone           str
  utc_offset_hours        float
  tzname                  str
  dst_ambiguous           bool
  dst_nonexistent         bool
  swe_flags               int      exact flags passed to swe.calc_ut
  ephemeris_actually_used str      "swieph" | "moshier" | "jpl" (as reported by swe)
  swiss_ephemeris_version str
  pyswisseph_version      str
```

The `config` snapshot is a `CalculationConfig`: `zodiac` (sidereal only),
`ayanamsha` (default `lahiri`; also `raman`, `krishnamurti`, `fagan_bradley`,
`true_chitra`), `node_type` (`mean` default, or `true`), `house_system`
(`whole_sign` default; also equal, placidus, koch, regiomontanus, campanus,
porphyry, sripati) and `ephemeris_mode` (`swieph` default). Unknown options are
rejected, never silently coerced.

## 3. The body catalog

The engine computes twelve bodies in this canonical output order: **Sun, Moon,
Mercury, Venus, Mars, Jupiter, Saturn, Uranus, Neptune, Pluto, Rahu, Ketu.** The
lunar nodes follow the documented Vedic convention: Rahu is the Mean Node by
default (True Node when configured), and Ketu is *derived* as `(Rahu + 180°) mod
360°` — Swiss Ephemeris has no dedicated Ketu body, so deriving it is the
standard, unambiguous approach. The minimal verification subset the engine must
be able to compute is Sun, Moon, Mars, Jupiter, Saturn, Rahu, and Ketu.

## 4. The composite report envelope

`service.full_report` composes the chart and the seven derived engines into one
document. This is the frozen boundary consumed by the reviewed rule layer, the AI
interpretation layer, and the app. Its shape is version‑pinned
(`report_version = 1`) and validated by `report_contract.py` and `@astrova/core`.

```
Report (envelope)
  report_version   const 1
  conventions      composite conventions block (§4.1)
  chart            StructuredChart.to_dict()  (validated coarsely; owned by contract.py)
  sections         { <section key>: ReportSection }   partial map (§4.2)
  highlights       string[]                   factual restatements, no new claims
  verification     aggregated integrity block (§4.3)
```

The validator checks the **outer envelope only** — it does not re‑validate the
internals of each engine's section payload (each engine owns that) nor the full
chart body (owned by `contract.py`). It is pure, never raises, never mutates its
input, and returns a list of path‑tagged violation strings; an empty list means
the report conforms.

### 4.1 Composite `conventions`

```
conventions
  system          const "astrova_composite_report"
  report_version  const 1
  scope           str     (a composition of the engines; adds no data, no interpretation)
  sections        const [ "vargas","aspects","dignities","ashtakavarga",
                          "shadbala","yogas","gochara" ]
  verification    str     (how to read the per-section integrity statuses)
```

### 4.2 The `sections` map — a polymorphic wrapper

`sections` maps a subset of the seven known section keys to one of two shapes. A
section that ran carries its engine payload, which always includes its own
`conventions` object. A section that *could not* be computed for this chart is
reported honestly — never fabricated:

```
ReportSection  =  EngineSection            { conventions: {...}, ...engine payload }
               |  SectionUnavailable       { available: false, reason: <str> }
```

A report may carry only a *subset* of sections (for example when a caller
requested specific ones, or when gochara is omitted for lack of a transit chart).
Unknown section keys are a contract violation.

### 4.3 The aggregated `verification` block

This is where the system's honesty about *astrological* verification lives. It
collects each engine's own status verbatim, so a reader can see exactly which
sections are not yet independently cross‑checked, and which items were
deliberately deferred rather than invented.

```
verification
  note                        str
  pending_stage1_crosscheck   sectionKey[]        sections not yet independently cross-checked
  deferred                    DeferredEntry[]      { section, name: str|null, reason: str|null }
  per_section                 PerSectionEntry[]

PerSectionEntry
  section                     sectionKey
  system                      str | null
  pending_stage1_crosscheck   bool
  verification                str?                 (passed through from the engine)
  undisputed_asserted         any?
  convention_flagged          any?
  deferred                    any[]?
```

A structurally valid report can — and often will — have a non‑empty
`pending_stage1_crosscheck`. **Structural validity says nothing about
astrological verification.** The two are separate promises, and the envelope is
designed so a consumer can always tell them apart.

## 5. Versioning

`report_version` and the contract are pinned together: `report_contract.py`
asserts at import time that its version matches `report.REPORT_VERSION`, and
`@astrova/core` mirrors the same constant, with the cross‑language agreement test
failing loudly if either drifts. Any change to the envelope's shape must bump the
version and update the contract in the same change — so the promise and its
checkers can never fall silently out of step. The machine‑readable `schema()`
(available identically from the Python contract and from `@astrova/core`) is the
authoritative, always‑current description of the envelope for tooling and codegen.
