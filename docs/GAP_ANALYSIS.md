# Astrova — Gap Analysis vs. "Complete Astrology Platform" Specification

**Date:** 2026-08-21
**Author:** Engine/architecture review
**Method:** Full read-only inspection of the monorepo (engine, API, `@astrova/core`, mobile) against the 33-section platform specification.

---

## 0. TL;DR

Astrova already has a **world-class deterministic calculation core** — arguably the hardest 70% of the spec's *math* is done and tested (621 engine tests). What is missing is almost entirely **product surface and framing**: exposing what the engine already computes, generalizing the one existing "reading" into a life-area framework, an "Ask Astrova" question flow, multi-profile UX, compatibility (the one genuinely missing calculation), and a decision about location breadth and the AI layer.

The single most important thing to decide before building: **the spec is written cloud-first (live geocoding API + LLM interpretation + many server endpoints), but this app's binding, hard-won requirement is *completely offline, no server*.** These can be reconciled — the spec itself is designed to degrade offline — but the reconciliation determines the entire implementation. See §6.

Status legend: ✅ Done · 🟡 Partial · ❌ Missing · 🧭 Decision needed

---

## 1. Python calculation engine (`services/ephemeris/`)

This is the strongest part of the codebase and the source of truth. Swiss Ephemeris (pyswisseph) is the *only* backend, imported lazily in `engine.py`; every other layer is pure and offline-testable. Hard-fail / never-fabricate is enforced at multiple layers (`errors.py`, `invariants.py`).

| Capability | Status | Where / notes |
|---|---|---|
| Ascendant/Lagna, MC | ✅ | `engine.py` via `swe.houses_ex` (sidereal) |
| 9 grahas (Sun–Saturn, Rahu mean-node, Ketu derived) + outer planets | ✅ | `engine.py`, `bodies.py` |
| Houses (whole-sign), signs, degrees | ✅ | `engine.py`, `vedic_math.py` |
| Nakshatra + pada (27 nakshatras, lords/deities/symbols) | ✅ | `vedic_math.py` |
| Retrograde | ✅ | speed<0 via `FLG_SPEED` |
| Dignity: exalted/debilitated/own/moolatrikona + panchadha maitri | ✅ | `dignities.py` (7 classical grahas; **Rahu/Ketu deliberately refused** — raises) |
| **Combustion** | ❌ | Not calculated anywhere (only referenced as a caveat inside one yoga) |
| Divisional charts **D1–D60 (all 16 Shodasavarga)** | ✅ | `vargas.py` — D1,D2,D3,D4,D7,D9,D10,D12,D16,D20,D24,D27,D30,D40,D45,D60. Sign outputs flagged "pending stage-1 cross-check" |
| **Vimshottari dasha** — Maha/Antar/**Pratyantar** (3 levels) + active-period finder | ✅ | `dasha.py`: `DashaPeriod{lord,level,start_iso,end_iso,duration_years,sub_periods}`, `find_active()` returns current maha/antar/pratyantar + remaining days. Lives at `chart.dashas`. Service default depth = 2 |
| Yogas: Pancha Mahapurusha (5), Gaja-Kesari, Budha-Aditya, Chandra-Mangala, Sunapha/Anapha/Durudhara, Adhi, Parivartana | ✅ | `yogas.py` (function-based, tiered by confidence) |
| Doshas: Mangal/Manglik, Kaal-Sarpa, Kemadruma | ✅ | `yogas.py` |
| Yogas deliberately deferred: Raja, Dhana, Neecha Bhanga, Sade Sati | 🟡 | Marked deferred, never faked |
| Yoga **registry / plugin architecture** (spec §7) | 🟡 | Detection exists but as functions, not the modular registry the spec sketches |
| Aspects (graha drishti, special aspects) | ✅ | `aspects.py` |
| Ashtakavarga (BAV + SAV) | ✅ | `ashtakavarga.py` |
| Shadbala (six-fold strength) | 🟡 | `shadbala.py` — sthana/dig/kala/cheshta/naisargika done; **drik-bala & ayana-bala return None** (honestly marked incomplete) |
| Gochara transits (vs natal Moon/Lagna) | ✅ | `gochara.py`: `transit_house`, benefic houses, vedha, AV strength |
| **Compatibility / Ashtakoota / Guna Milan / synastry** | ❌ | **Does not exist anywhere** — no module, no function. The one genuinely missing calculation domain |
| Report contract envelope + validator | ✅ | `report.py`, `report_contract.py`; `full_report()` emits `{report_version, conventions, chart, sections, highlights, verification}` |
| Golden regression fixtures | 🟡 | 12 *pending* fixtures with null expecteds; stage-2 regression test skips until real ephemeris + frozen goldens exist |
| Geocoding inside engine | ❌ by design | Engine receives `BirthData{lat, long, iana_timezone,...}` already resolved; tz→UTC via stdlib `zoneinfo` (historical offsets honored for a given zone id) |

**Engine verdict:** essentially complete for a v1 platform. Real gaps: **compatibility (missing entirely)**, combustion, shadbala completion, and promoting pending fixtures to golden. Everything else the spec's "chart data" phase asks for is already computed.

---

## 2. FastAPI backend (`apps/api/`)

Thin, stateless wrapper over the engine. **Exactly two endpoints exist.**

| Endpoint | Status | Notes |
|---|---|---|
| `GET /health` | ✅ | liveness only |
| `POST /api/v1/charts` | ✅ | birth data → full report envelope, returned verbatim |
| `POST /api/v1/locations/search` · `/resolve` | ❌ | no location service in API at all |
| `GET /api/v1/charts/{id}/{planets,houses,nakshatras,yogas,dashas,transits}` | ❌ | none exist; everything is inside the one report. (Also: API is stateless, so there is no `{id}` to GET — charts aren't stored server-side) |
| `POST /api/v1/analysis` · `/questions` · `/compatibility` | ❌ | none exist |
| `GET/POST/PATCH/DELETE /api/v1/profiles` | ❌ | profiles are a *mobile local* concept only |
| Transits in report | 🟡 | `gochara` section always returns `{available:false}` in v1 (needs a second transit chart the API never supplies) |
| Statelessness / no DB / no auth | ✅ | confirmed — deliberate |
| AI / LLM integration | ❌ | none anywhere; no API keys |
| Versioning (`/api/v1`) | ✅ | health sits outside the prefix |
| Tests | ✅ | ~34 cases across pure/HTTP/integration tiers |

**API verdict:** correct and clean, but only covers chart calculation. Every "resource" endpoint the spec lists is missing. **Whether we even need most of them depends on the offline decision** — in an offline-first app, per-resource endpoints are unnecessary because the mobile app holds the full report locally and can derive planets/houses/dashas/yogas/transits from it without a round-trip.

---

## 3. Shared contracts (`@astrova/core`, `packages/core/`)

| Item | Status | Notes |
|---|---|---|
| Report envelope types (`AstrovaReport`, `ReportChart`, `ReportSection`, …) | ✅ | `report.ts` |
| Runtime validator (`validateReport`/`assertValidReport`) proven byte-identical to Python | ✅ | `validate.ts` + cross-language agreement test |
| Pinned version + section universe | ✅ | `version.ts` (`DERIVED_SECTIONS`) |
| Zero-dependency, no build step (consumed via `src/index.ts`) | ✅ | |
| **Location / BirthProfile / analysis / question / compatibility types** | ❌ | none — core is report-only today. The package header explicitly anticipates "the Phase-4 AI interpretation layer," so this extension was designed for |
| Request-side mirrors (`BirthDataInput`, `ChartOptionsInput`) | ✅ | live in `apps/mobile/src/contract/requests.ts` (could be promoted to core) |

**Core verdict:** solid boundary; needs new shared types for profiles, location, analysis intents, and (later) questions/compatibility. This is where the spec's "keep request/response contracts in the shared TS package" should land.

---

## 4. Mobile app (`apps/mobile/`, Expo + Expo Router)

| Area | Status | Notes |
|---|---|---|
| Navigation | 🟡 | Only **2 tabs**: Charts, Settings. Plus new-chart modal + chart detail + not-found. Spec wants Home / My Charts / Ask Astrova / Daily Insights / Reports / Profile |
| Chart calculation path | ✅ | `ChartCalculator` seam with on-device (Chaquopy/pyswisseph) **and** HTTP impls; routes by native-module presence; both hard-fail on contract drift |
| Offline place search (297 cities) + manual lat/long/tz fallback | 🟡 | `PlaceField.tsx` + `search.ts` + `data/places.ts` (46 KB, 297 curated cities). Works offline & coordinate-free — but **297 cities ≠ "any village worldwide"** the spec demands |
| Multi-profile | 🟡 | Storage/repository/store fully support N profiles (`Profile{id,name,birth,...}`), but **no profile UI** — `useCreateChart` mints a new profile per chart. No self/partner/child model, no relationship field |
| Report rendering | 🟡 | Detailed: ascendant, planets, houses, dasha timeline. The **other 7 engine sections (vargas, aspects, dignities, ashtakavarga, shadbala, yogas, gochara) are only shown as presence *badges*** — computed but not displayed. Large latent value |
| Reading/analysis feature | 🟡 | **Career only** (`features/reading/career.ts` + card), grounded strictly in engine values, degrades gracefully, always caveated. Proven pattern, one instance |
| Ask Astrova / chat / free-form questions | ❌ | does not exist |
| Daily insights | ❌ | does not exist |
| Compatibility screen | ❌ | does not exist (and no engine to back it) |
| Conversation history storage | ❌ | no model/key/repo |
| Remedies | ❌ | does not exist |
| Theme / component library ("celestial dark") | ✅ | rich, well-factored (`Card`, `Text`, `Badge`, `SignGlyph`, state views, typed theme) |
| Local persistence (swappable repo/StorageDriver) | ✅ | `astrova:v1` namespace; profiles, chart summaries+records, preferences |
| Mobile tests | ❌ | none exist |

**Mobile verdict:** strong foundation (calculation, storage, theme, one reading), but the *product* is a single-shot chart-and-career-report. The spec's breadth (life areas, questions, profiles, insights, compatibility) is where most net-new work lives — and much of it is **surfacing/framing data the engine already produces**, not new math.

---

## 5. Location & timezone (cross-cutting)

| Spec requirement | Status | Notes |
|---|---|---|
| Resolve *any* city/town/village/locality worldwide | 🟡→❌ | Only 297 curated cities offline. Not "essentially any valid location" |
| lat/long/timezone/country/state/canonical name | 🟡 | Dataset has `{name, admin, country, cc, lat, lng, tz(IANA), pop, aliases}` — has country + admin, but only for 297 places |
| Proper geocoding provider (not a tiny hardcoded DB) | 🧭 | Currently *is* a curated DB. Spec explicitly says don't do this — **but that collides with offline-first** (see §6) |
| Resolve first, store normalized coords, calc from coords | ✅ | Exactly how it works today |
| Manual coordinate fallback | ✅ | `PlaceField.tsx` collapsible manual entry |
| Historical timezone / DST / historical offset | 🟡 | `zoneinfo` applies a zone's *historical* offsets & DST correctly for a given IANA id; but tz is picked as the city's *current* zone id — no birth-date-aware boundary resolution. Adequate for the vast majority of cases; edge cases (zone id changes, near-boundary towns) not handled |
| Location caching | 🟡 | N/A while fully local (no external calls to cache); becomes relevant only if online geocoding is added |

---

## 6. 🧭 The central decision: offline-first vs. the cloud-first spec

The specification is written in the idiom of a hosted product like AstroTalk: **live geocoding API**, **LLM interpretation**, and **many server endpoints**. But this project has a binding, explicitly-stated, expensively-learned requirement:

> "I want everything to be run offline in my mobile app … I want this app completely offline."

The good news: **the spec itself mandates graceful offline degradation** ("astrology calculations should remain as independent from external services as possible"; "the deterministic chart should still work" if AI is unavailable). So the two are reconcilable. There are two real decision points:

**(A) Location breadth.** To get "any town worldwide" *and* stay offline, the path is a **large bundled offline gazetteer** (e.g. GeoNames `cities500`/`cities1000` → tens/hundreds of thousands of populated places, with per-place IANA timezone) shipped in the app, replacing/augmenting the 297-city file. Alternative: optional online geocoding with offline fallback — but any online dependency weakens "completely offline." Recommendation: **offline gazetteer**, keeping the current search + manual fallback UX.

**(B) The AI interpretation layer.** True natural-language LLM interpretation needs either a server or an on-device model — both at odds with "no server / completely offline" today. The already-approved direction was **"grounded now, oracle later."** The offline-compatible way to deliver the spec's "Ask anything about your chart" is:
- Generalize the proven career-reading pattern into a **life-area analysis framework** (career, finance, marriage, education, family, health, children, travel, spirituality, personality, timing, …), each grounded strictly in engine values.
- Add a **rule-based intent classifier** (keyword/pattern → intent, with an "other/general" fallback) so a free-form question routes to the right analysis — **no LLM required**, fully offline, never fabricates.
- Keep a clean seam so a real LLM "oracle" can be slotted in later (server or on-device) **as an enhancement**, exactly as `@astrova/core`'s header already anticipates.

This preserves the offline guarantee, delivers the free-form Q&A experience, and reuses the strongest existing pattern.

---

## 7. Feature-by-feature scorecard (spec §1's 28 capabilities)

✅ Birth-chart generation · ✅ Vedic reports (envelope) · ✅ Dashas · ✅ Transits (engine; not surfaced) · ✅ Yogas · ✅ Houses · ✅ Planets · ✅ Nakshatras · ✅ Divisional charts (all 16)
🟡 Accurate birth-place resolution (297 cities) · 🟡 Multiple life-area analyses (career only) · 🟡 Saved charts (yes) / Multiple profiles (data yes, UI no) · 🟡 Timing/future periods (dasha math yes, framing partial) · 🟡 Personalized recommendations (highlights only)
❌ Free-form questions · ❌ AI-assisted interpretation · ❌ Compatibility/relationships (no engine) · ❌ Remedies · ❌ Conversation history · ❌ Daily insights · ❌ Health/children/travel/spirituality/family/finance/education/marriage life-area readings (framework absent)

---

## 8. Proposed phased plan (offline-first reconciliation)

Ordered for maximum user value under the offline constraint, reusing existing strengths. Tests run after each phase; nothing fabricated — unimplemented pieces get an interface + honest "unavailable" status.

- **Phase 1 — Location breadth (offline).** Replace the 297-city file with a bundled GeoNames-derived offline gazetteer (+per-place IANA tz), keep search + manual fallback, add country/state to results. Optional birth-date-aware tz refinement later.
- **Phase 2 — Surface what the engine already computes.** Render the 7 badged sections (vargas D1/D9/D10 first, yogas & doshas, dignities, aspects, ashtakavarga, shadbala, gochara) and full dasha tree (maha→antar→pratyantar with "current period" highlighting). Huge value, pure UI over existing data.
- **Phase 3 — Life-area analysis framework.** Generalize `career.ts` into a modular framework + registry; add finance, marriage/relationship, education, family, health, children, travel, spirituality, personality, timing — each grounded, caveated, degrading honestly.
- **Phase 4 — Ask Astrova (offline).** Rule-based intent classifier + context builder + "Ask Astrova" screen + conversation history storage + follow-up suggestions. LLM "oracle" left as a documented seam.
- **Phase 5 — Compatibility + Daily Insights + Remedies + Multi-profile UX.** Build the missing Ashtakoota/Guna Milan engine (new deterministic module + tests); deterministic daily insight; rule-based remedy catalog; profile hub (self/partner/child).
- **Phase 6 — Hardening.** Mobile tests, error/offline states, promote golden fixtures, combustion + shadbala completion, docs, performance.

**Backward compatibility:** the existing chart API and report contract stay unchanged; all additions are additive (new engine modules, new shared types, new screens). No rewrite of working components.
