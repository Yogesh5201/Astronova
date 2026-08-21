# Offline engine — architecture & build guide (Android)

This explains how the mobile app calculates charts **fully offline**, how the
pieces fit, and exactly how to build and verify the offline APK.

> **Spike result (2026-08-20):** the `offline` EAS build integrated everything
> end-to-end and failed at exactly one predicted step — Chaquopy cannot *compile*
> `pyswisseph`'s C extension from source, and no prebuilt Android wheel for it
> exists in Chaquopy's package index. The resolution is a **one-time wheel
> build**: you build a Chaquopy-compatible `pyswisseph` wheel and commit it, after
> which every offline build just installs it. Full instructions:
> [`../native/pyswisseph-wheel/README.md`](../native/pyswisseph-wheel/README.md).
> Until that wheel is present the app still runs — it falls back to the online
> calculator (see "Fallback", below) — but it won't compute offline.

---

## What "offline" means here

Two things were already fully on-device before this work: **all user data**
(profiles, saved charts, generated reports, history, preferences) lives in local
device storage, and the app never needed a login. The one thing that still
required a server was the **calculation** itself, because the deterministic
engine is Python + Swiss Ephemeris and React Native runs JavaScript.

This feature closes that gap by running the **exact, unmodified** Python engine
*inside the app* via Chaquopy (embedded CPython) + Swiss Ephemeris
(`pyswisseph`). After it's enabled, the app needs **no network at all** to
produce a chart.

Non-negotiable integrity rules this design keeps:

- **Swiss Ephemeris only.** The offline path runs the same `pyswisseph` the
  server uses. No JavaScript astronomy library is ever substituted.
- **Same engine, one source of truth.** We do not reimplement any astrology in
  Kotlin or JS. The engine package is *copied* into the build unmodified.
- **Hard-fail, never fabricate.** If Swiss Ephemeris or its data can't load, the
  app surfaces an honest error (or falls back to online) — it never invents a
  chart or silently drops to a lower-precision method.

---

## Architecture

```
 React UI  ──uses──▶  ChartCalculator (interface)         src/api/types.ts
                          ├── AstrovaApiClient   (kind:'http')      src/api/client.ts      ── HTTP ▶ stateless API
                          └── OfflineEngineClient(kind:'on-device') src/engine/OfflineEngineClient.ts
                                     │  JSON.stringify(birth, options)
                                     ▼
                          AstrovaEngine  (Kotlin, local Expo module) modules/astrova-engine/
                                     │  reflection → Chaquopy
                                     ▼
                          astrova_mobile_bridge.py  (thin marshaller) native/python/astrova_mobile_bridge.py
                                     │  calculate_chart → full_report
                                     ▼
                          astrova_ephemeris  (THE engine, unchanged)  services/ephemeris/…
                                     │
                                     ▼
                          Swiss Ephemeris (pyswisseph) + .se1 data files
```

**Which calculator runs is decided once,** in `src/api/ApiProvider.tsx`:

1. an injected `calculator` (tests) wins; else
2. if `isOnDeviceEngineAvailable()` (native module present **and** the Python
   runtime is linked in), use `OfflineEngineClient`; else
3. fall back to `AstrovaApiClient` (HTTP).

Because both implement the same `ChartCalculator` interface and both return the
engine's frozen report envelope **validated by `@astrova/core` `validateReport`
before returning**, nothing above the seam (screens, stores, `useCreateChart`)
changes. Online and offline failures surface as the *same* `ApiError` codes, so
the UI renders them identically.

### Why Kotlin talks to Chaquopy by reflection

Chaquopy is applied to the **app** module (by the config plugin); the native
module is a separate Gradle library. Reflection lets the module compile with no
compile-time dependency on Chaquopy, so any build that *doesn't* enable the
plugin still compiles and simply reports the engine as unavailable → HTTP
fallback. See the comments in `AstrovaEngineModule.kt`.

### The parts (all already written)

| Part | Path | Role |
|---|---|---|
| Calculator seam | `src/api/types.ts` | `ChartCalculator` interface |
| Provider | `src/api/ApiProvider.tsx` | auto-selects on-device vs HTTP |
| Offline client | `src/engine/OfflineEngineClient.ts` | marshals to native, validates report |
| Native accessor | `src/engine/AstrovaEngineNative.ts` | optional-module lookup + availability |
| Native module | `modules/astrova-engine/…/AstrovaEngineModule.kt` | JS↔Python, extracts `.se1` |
| Python bridge | `native/python/astrova_mobile_bridge.py` | engine adapter (no astrology of its own) |
| Config plugin | `plugins/withAstrovaChaquopy.js` | injects Chaquopy + copies engine/data/wheels at prebuild |
| Prebuilt wheel | `native/wheels/pyswisseph-*.whl` | Chaquopy-compatible `pyswisseph`, installed via `--find-links` |
| Wheel-build kit | `native/pyswisseph-wheel/` | one-time Docker build that produces the wheel above |
| Offline profile | `eas.json` → `offline` | sets `ASTROVA_OFFLINE=1` |
| Upload rule | `.easignore` | ships the git-ignored `.se1` data to EAS |

---

## Build the offline APK

### 0. Prerequisites

- **The `pyswisseph` wheel is built and committed** at `native/wheels/`. This is
  the one-time step that resolves the spike failure — see
  [`../native/pyswisseph-wheel/README.md`](../native/pyswisseph-wheel/README.md).
  Without it the build fails at the pip step (Chaquopy can't compile the C
  extension). If your Chaquopy version differs from `CHAQUOPY_VERSION` in
  `plugins/withAstrovaChaquopy.js`, keep the wheel's `cp<py>`/ABI tags in sync.
- Your Swiss Ephemeris data files `sepl_18.se1` and `semo_18.se1` are present at
  `<repo>/ephe/` (or set `ASTROVA_MOBILE_EPHE_DIR` to their folder).
- EAS CLI is set up (you already build the online APK this way).

### 1. Confirm the plugin will fire

The plugin is a **no-op unless `ASTROVA_OFFLINE=1`**. The `offline` EAS profile
sets it. Nothing else you build changes.

### 2. Build

```bash
cd apps/mobile
eas build --profile offline --platform android
```

What happens on EAS:

1. `.easignore` lets EAS upload the `.se1` data (normally git-ignored).
2. EAS runs `expo prebuild`; the config plugin copies the engine package, the
   bridge, the `.se1` files, **and the prebuilt `pyswisseph` wheel** into the
   generated `android/` project, applies Chaquopy, pins the ABI(s), and pip-
   installs `pyswisseph` (from the local wheel via `--find-links`) + `tzdata`.
3. Gradle builds an APK with CPython + Swiss Ephemeris embedded.

Install the resulting APK on your device.

> Prefer to prebuild locally first? `ASTROVA_OFFLINE=1 npx expo prebuild -p android`
> generates `android/` (pure file work — no NDK, fine on Windows) so you can
> inspect `android/app/src/main/python/` and `.../assets/astrova-ephe/` before
> building.

### 3. Verify it's genuinely offline

1. Put the device in **airplane mode** (or never start the API server).
2. Create a new chart. It should compute and save with no network.
3. On a saved offline chart, provenance is recorded: `apiBaseUrl` is
   `"on-device"` (the HTTP path stores the server URL instead).

A quick engine self-check is available too: `OfflineEngineClient.getHealth()`
calls the native `probe()`, which imports Swiss Ephemeris and checks the data
dir — returning `status:"ok"` only when a real calculation could succeed.

---

## Fallback (why this is safe to ship)

The offline module is **optional** by construction:

- In Expo Go, iOS, or any build **without** the `offline` profile, the native
  module isn't present (or the Python runtime isn't linked), so
  `isOnDeviceEngineAvailable()` is false and the app uses the HTTP calculator —
  exactly as it does today. Dev on a simulator is unchanged.
- If the module is present but the runtime can't run, calls return an honest
  `engine_unavailable` error rather than a fake chart.

So enabling this cannot silently degrade correctness, and leaving it disabled
cannot break the existing app.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Prebuild throws `Missing Swiss Ephemeris data …` | `.se1` files not found | Put `sepl_18.se1`/`semo_18.se1` in `<repo>/ephe/` or set `ASTROVA_MOBILE_EPHE_DIR`. |
| EAS build: `Chaquopy cannot compile native code` for `pyswisseph` | the wheel isn't present, so pip fell back to the sdist | Build & commit the wheel to `native/wheels/` — see [`../native/pyswisseph-wheel/README.md`](../native/pyswisseph-wheel/README.md). |
| Prebuild warns `No prebuilt wheels found …` | `native/wheels/` is empty | Same fix — the build will fail at pip until the wheel is there. |
| App can't load `pyswisseph` at runtime though the build passed | wheel tags don't match the runtime Python/ABI | Rebuild the wheel with matching `cp<py>`/ABI tags (see the wheel README's confirm table). |
| Gradle: plugin `com.chaquo.python` not found | wrong Chaquopy version / repo | Verify `CHAQUOPY_VERSION` and the `chaquo.com/maven` repo for your AGP. |
| Could not inject classpath/apply … (plugin error) | Expo changed the gradle template | Follow the error's manual-edit hint; the anchors are simple to adjust. |
| App runs but every chart errors `ephemeris_data_missing` | data didn't ship | Confirm `.easignore` uploaded `ephe/*.se1`; check `assets/astrova-ephe/` in the prebuilt `android/`. |
| App uses the server even offline-built | module not linked | Confirm you built the `offline` profile; check `isEngineAvailable()` returns true. |

---

## Known limitations (by design)

- **Android only.** iOS embedding of CPython is a separate, larger effort; the
  config plugin and native module are Android-only. iOS continues to use the
  HTTP calculator.
- **APK size.** CPython + `pyswisseph` + ~1.8 MB of `.se1` data add tens of MB.
  Shipping a single ABI (`arm64-v8a`) keeps it smaller.
- **Licensing.** `pyswisseph` wraps Swiss Ephemeris under **AGPL-3.0**. Fine for
  a personal build; if you ever distribute commercially, review the AGPL or
  Astrodienst's professional license.
- **Same math, guaranteed.** The mobile `options` → engine mapping in the bridge
  is identical to the server route (`sections`→`include`, `dasha_levels`→
  `calculate_chart`, `vargas`/`node_aspects`/`mangal_include_second` pass-through
  with the same defaults), so an offline chart equals the online chart for the
  same input.
```
