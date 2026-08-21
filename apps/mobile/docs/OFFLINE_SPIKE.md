# Offline engine feasibility spike — pyswisseph under Chaquopy on Android

**Status:** REQUIRED GATE. Do this *before* wiring the full integration
(config plugin + native module into a real app build). It exists to answer one
risky yes/no question cheaply, so we don't discover a dead end after a day of
plumbing.

---

## The one question this spike answers

> Can the `pyswisseph` C extension **build/install and import** inside an
> Android app via **Chaquopy**, for the ABIs we ship?

Everything else in the offline design is already done and low-risk:

- the deterministic engine is unchanged and importing it does **not** import
  Swiss Ephemeris (verified);
- the on-device Python bridge (`native/python/astrova_mobile_bridge.py`) is
  written and tested against the real engine (its error paths included);
- the TypeScript seam (`ChartCalculator` → `OfflineEngineClient`) and the Kotlin
  module (`modules/astrova-engine`) are written and fall back to HTTP when the
  engine is absent.

The **only** genuinely uncertain piece is whether Chaquopy can produce a
loadable `swisseph` native module. `pyswisseph` is a single self-contained C
extension (no third-party native deps beyond libc/libm), which is the *good*
case for Chaquopy — but "good odds" is not "known", so we measure it.

> Integrity rule (non-negotiable): the offline path must run **Swiss Ephemeris**
> (via `pyswisseph`), hard-fail if it can't, and never silently fall back to a
> different astronomy library. This spike either unlocks that, or tells us to
> stay on the HTTP engine for calculation. It never licenses swapping in a
> pure-JS ephemeris.

---

## Why this is separate from the app

We test Chaquopy + pyswisseph in the **smallest possible harness** so the
build-fix loop is seconds, not a full Expo prebuild + EAS cycle. Two ways to run
it — pick whichever matches your setup:

- **Option 1 (fastest, recommended): a throwaway bare Android project.** Just
  Gradle + Chaquopy + one Kotlin line. No React Native, no Expo. Best iteration
  speed and the clearest signal.
- **Option 2 (no local Android SDK): a minimal EAS dev build.** If your Windows
  box can't build Android locally (the reason we use EAS for the app), run the
  same test through EAS with a stripped-down config.

---

## Option 1 — throwaway bare Android project

Create an empty Android app (Android Studio "Empty Views Activity", or
`gradle init`), then add Chaquopy.

### `settings.gradle` (project level)

```gradle
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
        // Chaquopy's plugin + native package repository:
        maven { url "https://chaquo.com/maven" }
    }
}
```

### `app/build.gradle`

```gradle
plugins {
    id 'com.android.application'
    id 'org.jetbrains.kotlin.android'
    id 'com.chaquo.python'          // <-- Chaquopy
}

android {
    namespace 'com.example.swetest'
    compileSdk 34
    defaultConfig {
        applicationId "com.example.swetest"
        minSdk 24
        targetSdk 34
        versionCode 1
        versionName "1.0"

        ndk {
            // Ship both common device ABIs AND the emulator ABI so you can test
            // on either. Trim later for the real app to cut size.
            abiFilters "arm64-v8a", "x86_64"
        }

        python {
            // Pin the SAME version the engine expects (services/ephemeris:
            // pyswisseph>=2.10.3.2,<3). Try the newest in-range first; if the
            // build fails, walk backwards (see the fallback tree).
            pip {
                install "pyswisseph==2.10.3.2"
            }
        }
    }
}

dependencies { }
```

> Chaquopy version: use the latest that supports your Android Gradle Plugin.
> Check the AGP↔Chaquopy compatibility note on chaquo.com and set the plugin
> version in your project-level `build.gradle`/`settings.gradle` accordingly.
> (I can't verify the current number offline — confirm it when you run this.)

### Kotlin — call it once on launch and log the result

Put this in the launcher Activity's `onCreate`:

```kotlin
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import android.util.Log

if (!Python.isStarted()) Python.start(AndroidPlatform(this))
val py = Python.getInstance()
val out = py.getModule("swetest_probe").callAttr("run").toString()
Log.i("SWETEST", out)
```

### `app/src/main/python/swetest_probe.py`

```python
def run():
    import swisseph as swe          # THE import that must succeed on-device
    ver = swe.version               # proves the native module actually loaded
    # A tiny sanity calc that needs NO .se1 data files (Moshier fallback is
    # fine HERE — this spike only proves the binding loads, not precision):
    jd = swe.julday(2000, 1, 1, 12.0)
    # Sun's tropical longitude on J2000 noon UT is ~280.4 degrees.
    lon = swe.calc_ut(jd, swe.SUN)[0][0]
    return f"OK swisseph={ver} jd={jd} sun_lon={lon:.4f}"
```

Build and run on a device/emulator whose ABI you included, then read logcat:

```
adb logcat -s SWETEST
```

---

## Option 2 — minimal EAS dev build (no local Android SDK)

If you can only build via EAS, run the same probe through a stripped Expo app:

1. In a scratch Expo app (or a throwaway branch of this one), add a **minimal**
   version of the Chaquopy config plugin that does ONLY:
   - apply `com.chaquo.python`,
   - add the `maven { url "https://chaquo.com/maven" }` repo,
   - `python { pip { install "pyswisseph==2.10.3.2" } }`,
   - `ndk { abiFilters "arm64-v8a" }` (real device) — skip x86_64 to shrink the
     EAS build,
   - drop `swetest_probe.py` into the android `python` source dir.
2. Call the probe from `App.tsx` on mount and render the string on screen (or
   `console.log` and watch `npx expo start --dev-client` logs).
3. Build: `eas build --profile development --platform android`, install, read
   the output.

This is the same experiment; it just pays the cloud-build latency instead of
needing a local NDK.

---

## PASS / FAIL criteria

**PASS** — all of:

1. Gradle build completes (Chaquopy resolved or built a `swisseph` wheel for the
   target ABI — watch the build log for a pyswisseph download/compile step).
2. The app launches without a `ClassNotFoundError` / `UnsatisfiedLinkError` /
   `ModuleNotFoundError: swisseph`.
3. The log prints `OK swisseph=<version> ... sun_lon=280.xxxx` (the Sun longitude
   near J2000 should be ~280.4°; if it's wildly off, the binding loaded but
   something's wrong — investigate before proceeding).

If PASS → proceed to the full integration in `OFFLINE_ENGINE.md`. Repeat the
build once with the FINAL `abiFilters` you intend to ship (at least
`arm64-v8a`), because a wheel can exist for one ABI and not another.

**FAIL** — any of: pip can't find/build a wheel; build errors compiling the C
extension; runtime `ModuleNotFoundError`/`UnsatisfiedLinkError`. Go to the tree
below.

---

## If it FAILS — fallback decision tree (in order)

Each step preserves the integrity rule (real Swiss Ephemeris, hard-fail, no
silent substitute). Stop at the first that works.

1. **Try other in-range pyswisseph versions.** Some releases build under
   Chaquopy when others don't. Walk `2.10.3.2` → other `2.10.x` within the
   engine's `>=2.10.3.2,<3` pin. (Do NOT exceed the pin without re-running the
   engine's golden regression on desktop first.)

2. **Check Chaquopy's prebuilt package repo / open issues.** If Chaquopy already
   ships a `pyswisseph` wheel, use that exact version. If others have filed
   Android build notes, follow them.

3. **Build a custom Android wheel for pyswisseph.** pyswisseph is one C file
   plus the Swiss Ephemeris C sources — a realistic candidate for cross-
   compilation. Build wheels for each ABI (Chaquopy's build tooling, or an
   Android cross-build via the NDK), host them, and point Chaquopy's `pip` at
   your wheel directory/index. More effort, but keeps the *exact* Python engine.

4. **NDK + JNI over the Swiss Ephemeris C library directly (no Python).** Compile
   the upstream Swiss Ephemeris C sources into a native lib and call the handful
   of functions we need via a thin JNI/Kotlin layer. This is still *the* Swiss
   Ephemeris, so numbers match — but it bypasses the Python engine, so the
   Kotlin layer must reproduce the engine's house/ayanamsha/derivation calls.
   Significant work; only if 1–3 fail and offline is still required.

5. **Official Swiss Ephemeris Java port (LAST resort, re-verification required).**
   Astrodienst publishes a Java port of Swiss Ephemeris. It is the same
   algorithms but a **different codebase**, so it is NOT automatically trustworthy
   under our rules: before shipping it you MUST cross-check its output against the
   Python golden fixtures (the two-stage verification) and only accept it if it
   agrees within the engine's existing tolerances. If it drifts, reject it.

6. **Stay online for calculation.** If none of the above is acceptable, the app
   already degrades cleanly: `isOnDeviceEngineAvailable()` returns false and the
   HTTP calculator is used. Everything *else* (profiles, saved charts, reports,
   history, preferences) is already fully offline/on-device. This is the honest
   floor — we do not fake offline calculation with a non-Swiss library.

---

## What to record after running it

Add a short result note to `OFFLINE_ENGINE.md` (or memory): PASS/FAIL, the
Chaquopy version, the pyswisseph version that worked, and the ABIs you verified.
That single line saves the next person from re-running the whole spike.
