/**
 * withAstrovaChaquopy — Expo config plugin that turns the managed Android build
 * into a fully-offline one by embedding CPython (Chaquopy) + the EXACT Python
 * engine + Swiss Ephemeris.
 *
 * It runs during `expo prebuild` and does four things:
 *
 *   1. (dangerous mod) Copies, into the generated android project:
 *        - the deterministic engine package  services/ephemeris/astrova_ephemeris
 *            -> android/app/src/main/python/astrova_ephemeris
 *        - the on-device bridge              native/python/astrova_mobile_bridge.py
 *            -> android/app/src/main/python/astrova_mobile_bridge.py
 *        - the Swiss Ephemeris data          <ephe>/sepl_18.se1, semo_18.se1
 *            -> android/app/src/main/assets/astrova-ephe/*.se1
 *      `src/main/python` is Chaquopy's DEFAULT source dir, so no srcDir wiring is
 *      needed. The engine is COPIED, never modified (respects "don't touch the
 *      engine"); the copy is a build artifact under the git-ignored android/.
 *
 *   2. (project build.gradle) Adds the Chaquopy Maven repo + Gradle classpath.
 *   3. (settings.gradle) Adds the Chaquopy Maven repo to pluginManagement and
 *      dependencyResolutionManagement (covers AGP's repo modes).
 *   4. (app build.gradle) Applies the plugin, pins the target ABIs, and pip-
 *      installs pyswisseph (Swiss Ephemeris) + tzdata (IANA zones on Android).
 *
 * INTEGRITY: if the .se1 data or the engine package is missing at prebuild time,
 * this plugin THROWS. We never produce a build that would silently lack Swiss
 * Ephemeris data (the engine hard-fails at runtime without it, but failing at
 * build time is louder and cheaper).
 *
 * NOTE (verify during the spike): the Chaquopy plugin version and the exact
 * Gradle DSL are version-sensitive and cannot be validated offline. The values
 * below are the modern (Chaquopy 15/16) shapes; confirm against chaquo.com for
 * your Android Gradle Plugin version and adjust CHAQUOPY_VERSION / the injected
 * blocks if a build fails. See docs/OFFLINE_SPIKE.md.
 */
const {
  withDangerousMod,
  withProjectBuildGradle,
  withAppBuildGradle,
  withSettingsGradle,
  withGradleProperties,
} = require('expo/config-plugins');
const fs = require('fs');
const path = require('path');

// ── Tunables (safe to edit) ──────────────────────────────────────────────────

/** Chaquopy Gradle plugin version. VERIFY against your AGP (see chaquo.com). */
const CHAQUOPY_VERSION = '15.0.1';

/** Pin pyswisseph inside the engine's supported range (>=2.10.3.2,<3). */
const PYSWISSEPH_SPEC = 'pyswisseph==2.10.3.2';

/** IANA tz database as a wheel — Android has no /usr/share/zoneinfo. */
const TZDATA_SPEC = 'tzdata';

/**
 * ABIs to ship. arm64-v8a covers essentially all real modern devices. Add
 * "x86_64" if you also run on an emulator (it enlarges the APK, and a wheel
 * must exist for each ABI — confirm in the spike).
 */
const ABI_FILTERS = ['arm64-v8a'];

/** Swiss Ephemeris data files the engine requires (natal Sun/Moon + planets). */
const REQUIRED_SE1 = ['sepl_18.se1', 'semo_18.se1'];

/** Android assets subfolder the native module extracts from (must match Kotlin). */
const EPHE_ASSET_DIR = 'astrova-ephe';

const MARKER = 'astrova-chaquopy'; // idempotency guard for gradle edits
const CHAQUO_MAVEN = 'https://chaquo.com/maven';

// ── Path resolution ──────────────────────────────────────────────────────────

/** apps/mobile -> repo root (two up). */
function repoRootFrom(projectRoot) {
  return path.resolve(projectRoot, '..', '..');
}

/**
 * Where the .se1 files live. Overridable via env so a local prebuild can point
 * at an uncommitted data dir; defaults to the repo-root `ephe/` folder.
 */
function epheSourceDir(projectRoot) {
  return (
    process.env.ASTROVA_MOBILE_EPHE_DIR ||
    path.join(repoRootFrom(projectRoot), 'ephe')
  );
}

function enginePackageDir(projectRoot) {
  return path.join(
    repoRootFrom(projectRoot),
    'services',
    'ephemeris',
    'astrova_ephemeris',
  );
}

function bridgeFile(projectRoot) {
  return path.join(projectRoot, 'native', 'python', 'astrova_mobile_bridge.py');
}

/**
 * Folder holding prebuilt native wheels (e.g. the pyswisseph Android wheel).
 * Chaquopy CANNOT compile C extensions from source, so pyswisseph must be
 * supplied as a wheel built for Chaquopy's target Python/ABI. Build it with
 * native/pyswisseph-wheel/ and drop the .whl here.
 */
function wheelsSourceDir(projectRoot) {
  return path.join(projectRoot, 'native', 'wheels');
}

/** Absolute dir the wheels are copied to inside the generated android project. */
function wheelsDestDir(platformProjectRoot) {
  return path.join(platformProjectRoot, 'app', 'wheels');
}

/** List *.whl filenames in a dir (empty array if the dir is absent). */
function listWheels(dir) {
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir).filter((f) => f.endsWith('.whl'));
}

// ── Small fs helpers ─────────────────────────────────────────────────────────

function ensureDir(dir) {
  fs.mkdirSync(dir, { recursive: true });
}

function rimraf(target) {
  if (fs.existsSync(target)) fs.rmSync(target, { recursive: true, force: true });
}

/** Copy a directory recursively, skipping caches/compiled junk. */
function copyDirClean(src, dest) {
  ensureDir(dest);
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    if (entry.name === '__pycache__' || entry.name.endsWith('.pyc')) continue;
    const from = path.join(src, entry.name);
    const to = path.join(dest, entry.name);
    if (entry.isDirectory()) copyDirClean(from, to);
    else fs.copyFileSync(from, to);
  }
}

// ── 1. Copy Python sources + Swiss Ephemeris data into the android project ────

function withPythonPayload(config) {
  return withDangerousMod(config, [
    'android',
    async (cfg) => {
      const { projectRoot, platformProjectRoot } = cfg.modRequest;

      const enginePkg = enginePackageDir(projectRoot);
      const bridge = bridgeFile(projectRoot);
      const epheDir = epheSourceDir(projectRoot);

      // Hard-fail early with actionable messages (never ship a broken engine).
      if (!fs.existsSync(enginePkg)) {
        throw new Error(
          `[${MARKER}] Engine package not found at ${enginePkg}. ` +
            `Expected services/ephemeris/astrova_ephemeris relative to the repo root.`,
        );
      }
      if (!fs.existsSync(bridge)) {
        throw new Error(
          `[${MARKER}] Bridge not found at ${bridge} (native/python/astrova_mobile_bridge.py).`,
        );
      }
      const missing = REQUIRED_SE1.filter(
        (f) => !fs.existsSync(path.join(epheDir, f)),
      );
      if (missing.length) {
        throw new Error(
          `[${MARKER}] Missing Swiss Ephemeris data ${missing.join(', ')} in ${epheDir}. ` +
            `Set ASTROVA_MOBILE_EPHE_DIR to the folder holding your .se1 files, ` +
            `or place them in <repo>/ephe/. The offline engine cannot run without them.`,
        );
      }

      const pythonDir = path.join(
        platformProjectRoot,
        'app',
        'src',
        'main',
        'python',
      );
      const assetsDir = path.join(
        platformProjectRoot,
        'app',
        'src',
        'main',
        'assets',
        EPHE_ASSET_DIR,
      );

      // Engine package: replace wholesale so it always tracks the source.
      const engineDest = path.join(pythonDir, 'astrova_ephemeris');
      rimraf(engineDest);
      copyDirClean(enginePkg, engineDest);

      // Bridge module (sits next to the package on sys.path).
      ensureDir(pythonDir);
      fs.copyFileSync(
        bridge,
        path.join(pythonDir, 'astrova_mobile_bridge.py'),
      );

      // Swiss Ephemeris data -> assets (the Kotlin module extracts these to
      // filesDir/astrova-ephe at first use).
      ensureDir(assetsDir);
      for (const f of REQUIRED_SE1) {
        fs.copyFileSync(path.join(epheDir, f), path.join(assetsDir, f));
      }

      // Prebuilt native wheels -> android/app/wheels/. Chaquopy installs these
      // via --find-links (see withChaquopyApp) instead of compiling from source
      // (which it can't). If none are present we DON'T fail here — we warn, and
      // the pip step will fail loudly for pyswisseph — because building the wheel
      // is a separate one-time step the user runs (native/pyswisseph-wheel/).
      const wheelsSrc = wheelsSourceDir(projectRoot);
      const wheels = listWheels(wheelsSrc);
      if (wheels.length) {
        const wheelsDest = wheelsDestDir(platformProjectRoot);
        ensureDir(wheelsDest);
        for (const w of wheels) {
          fs.copyFileSync(path.join(wheelsSrc, w), path.join(wheelsDest, w));
        }
      } else {
        console.warn(
          `[${MARKER}] No prebuilt wheels found in ${wheelsSrc}. Chaquopy cannot ` +
            `compile pyswisseph from source, so the build will FAIL at the pip ` +
            `step. Build the wheel first — see ` +
            `apps/mobile/native/pyswisseph-wheel/README.md.`,
        );
      }

      return cfg;
    },
  ]);
}

// ── 2. Project build.gradle: Chaquopy maven repo + classpath ─────────────────

function withChaquopyBuildscript(config) {
  return withProjectBuildGradle(config, (cfg) => {
    if (cfg.modResults.language !== 'groovy') {
      throw new Error(`[${MARKER}] Expected a Groovy android/build.gradle.`);
    }
    let contents = cfg.modResults.contents;
    if (contents.includes(`${MARKER}:classpath`)) return cfg; // idempotent

    // Add the maven repo to buildscript.repositories.
    contents = contents.replace(
      /buildscript\s*{\s*[\r\n]+([\s\S]*?)repositories\s*{/,
      (match) =>
        `${match}\n            maven { url "${CHAQUO_MAVEN}" } // ${MARKER}`,
    );

    // Add the Gradle classpath to buildscript.dependencies.
    contents = contents.replace(
      /(buildscript\s*{[\s\S]*?dependencies\s*{)/,
      `$1\n        classpath "com.chaquo.python:gradle:${CHAQUOPY_VERSION}" // ${MARKER}:classpath`,
    );

    if (!contents.includes(`${MARKER}:classpath`)) {
      throw new Error(
        `[${MARKER}] Could not inject the Chaquopy classpath into android/build.gradle. ` +
          `Add manually inside buildscript.dependencies: ` +
          `classpath "com.chaquo.python:gradle:${CHAQUOPY_VERSION}"`,
      );
    }
    cfg.modResults.contents = contents;
    return cfg;
  });
}

// ── 3. settings.gradle: Chaquopy maven repo for plugin + package resolution ──

function withChaquopySettings(config) {
  return withSettingsGradle(config, (cfg) => {
    let contents = cfg.modResults.contents;
    if (contents.includes(`${MARKER}:settings`)) return cfg;

    const repoLine = `        maven { url "${CHAQUO_MAVEN}" } // ${MARKER}:settings`;
    let injected = false;

    // Insert into every repositories { } block we can find (pluginManagement
    // and dependencyResolutionManagement both need it under modern AGP).
    contents = contents.replace(/repositories\s*{/g, (match) => {
      injected = true;
      return `${match}\n${repoLine}`;
    });

    // If settings.gradle has no repositories block (older layouts), that's fine
    // — the buildscript repo in project build.gradle still resolves the plugin.
    if (injected) cfg.modResults.contents = contents;
    return cfg;
  });
}

// ── 4. App build.gradle: apply plugin + ABIs + pip installs ──────────────────

function withChaquopyApp(config) {
  return withAppBuildGradle(config, (cfg) => {
    if (cfg.modResults.language !== 'groovy') {
      throw new Error(`[${MARKER}] Expected a Groovy android/app/build.gradle.`);
    }
    let contents = cfg.modResults.contents;
    if (contents.includes(`${MARKER}:apply`)) return cfg; // idempotent

    // 4a. Apply the plugin near the top (after the first apply plugin line).
    if (/apply plugin:/.test(contents)) {
      contents = contents.replace(
        /(apply plugin:.*\n)/,
        `$1apply plugin: "com.chaquo.python" // ${MARKER}:apply\n`,
      );
    } else {
      contents = `apply plugin: "com.chaquo.python" // ${MARKER}:apply\n` + contents;
    }

    // 4b. Add ndk abiFilters inside android { defaultConfig { } }.
    const abiList = ABI_FILTERS.map((a) => `"${a}"`).join(', ');
    contents = contents.replace(
      /(defaultConfig\s*{)/,
      `$1\n        ndk { abiFilters ${abiList} } // ${MARKER}:abi`,
    );

    // 4b-2. Ship the Swiss Ephemeris .se1 files UNCOMPRESSED.
    //
    // AAPT compresses assets by default. A COMPRESSED asset cannot be opened
    // with AssetManager.openFd() — it throws FileNotFoundException ("… it is
    // probably compressed") — which is exactly the failure that made on-device
    // calculation fail before. The native module now extracts via
    // assets.open() (which tolerates compression), so this is belt-and-braces:
    // it keeps the data uncompressed so extraction is a plain, fast byte copy
    // and the openFd() failure mode can never reappear. `noCompress 'se1'` is a
    // suffix match, so it covers every *.se1 file. Injected into `android { }`.
    contents = contents.replace(
      /(\nandroid\s*{)/,
      `$1\n    androidResources { noCompress 'se1' } // ${MARKER}:nocompress`,
    );

    // 4c. Append the chaquopy { } config block (Python deps). src/main/python is
    // the default source dir, so we only declare pip requirements here.
    //
    // pyswisseph is installed by its ABSOLUTE WHEEL PATH (from the committed
    // native/wheels/ source dir), NOT by name + --find-links. Why: with
    // `install "pyswisseph==X"` pip is always free to fall back to the PyPI
    // sdist, and it does so SILENTLY whenever the local wheel isn't found or is
    // judged tag-incompatible — then Chaquopy tries to compile the C extension
    // and fails (`Chaquopy cannot compile native code`). Handing pip the .whl
    // file directly removes that failure mode entirely:
    //   - pip cannot consult PyPI for a requirement given as a file path, so
    //     there is no silent sdist fallback;
    //   - it does not depend on the withPythonPayload copy having staged the
    //     file into android/app/wheels — native/wheels/ is part of the uploaded
    //     repo and is present on the same builder that runs gradle;
    //   - if the wheel's platform tag really were incompatible, pip fails LOUDLY
    //     ("... is not a supported wheel on this platform") instead of quietly
    //     downloading the sdist — so a failing build is immediately diagnostic.
    // The wheel's own Requires-Dist (chaquopy-libcxx) still resolves normally
    // from Chaquopy's package repo (we do NOT pass --no-index).
    const { projectRoot } = cfg.modRequest;
    const srcWheelDir = wheelsSourceDir(projectRoot);
    const pyswissephWheel = listWheels(srcWheelDir).find((w) =>
      /pyswisseph/i.test(w),
    );

    const pipLines = [];
    if (pyswissephWheel) {
      // Absolute path on the SAME machine that later runs gradle (EAS runs
      // prebuild + gradle in one job), so it always resolves to the real file.
      const wheelPath = path.join(srcWheelDir, pyswissephWheel);
      pipLines.push(`            install ${JSON.stringify(wheelPath)}`);
    } else {
      // No prebuilt wheel present. Pin by name so the build fails loudly at pip
      // (Chaquopy cannot compile the sdist) rather than silently shipping no
      // engine. withPythonPayload also warns in this case.
      pipLines.push(`            install "${PYSWISSEPH_SPEC}"`);
    }
    pipLines.push(`            install "${TZDATA_SPEC}"`);

    const chaquopyBlock = `
// ${MARKER}:block — embedded Swiss Ephemeris engine (see plugins/withAstrovaChaquopy.js)
chaquopy {
    defaultConfig {
        // Pin a Python version Chaquopy supports if the default causes issues:
        // version "3.11"
        pip {
${pipLines.join('\n')}
        }
    }
}
`;
    contents = contents.trimEnd() + '\n' + chaquopyBlock;

    cfg.modResults.contents = contents;
    return cfg;
  });
}

// ── 5. gradle.properties: restrict the whole build to our wheel's ABI(s) ─────

/**
 * Pin `reactNativeArchitectures` to exactly ABI_FILTERS (arm64-v8a).
 *
 * WHY THIS IS REQUIRED, not optional: in a React Native / Expo Android build the
 * set of ABIs is driven by the `reactNativeArchitectures` Gradle property (the
 * template default is `armeabi-v7a,arm64-v8a,x86,x86_64`). That property
 * OVERRIDES a manual `ndk { abiFilters ... }` in defaultConfig, so on the first
 * offline build the app compiled for all four ABIs. Chaquopy then tried to pip-
 * install pyswisseph once PER ABI — it used our wheel for arm64-v8a (success),
 * but for armeabi-v7a/x86/x86_64 there is no wheel, so it fell back to the PyPI
 * sdist and died with "Chaquopy cannot compile native code".
 *
 * We ship a single arm64-v8a wheel (that covers every modern 64-bit device),
 * so the build must target ONLY that ABI. Setting the property here is the
 * canonical RN lever and makes CMake, native-lib packaging, AND Chaquopy all
 * agree on the one ABI we have a wheel for. To also support an x86_64 emulator,
 * build a second wheel for that ABI and add it to both ABI_FILTERS and here.
 */
function withArchitecturesRestrictedToWheelAbi(config) {
  return withGradleProperties(config, (cfg) => {
    const value = ABI_FILTERS.join(',');
    const KEY = 'reactNativeArchitectures';
    const existing = cfg.modResults.find(
      (item) => item.type === 'property' && item.key === KEY,
    );
    if (existing) {
      existing.value = value; // e.g. "arm64-v8a"
    } else {
      cfg.modResults.push({ type: 'property', key: KEY, value });
    }
    return cfg;
  });
}

// ── compose ──────────────────────────────────────────────────────────────────

/** @param {import('expo/config').ExpoConfig} config */
module.exports = function withAstrovaChaquopy(config) {
  // GATE: this plugin only activates when ASTROVA_OFFLINE is set (the `offline`
  // EAS profile sets it). Left off, it is a complete no-op, so the existing
  // online builds (development/preview/production) are byte-for-byte unchanged
  // and CANNOT be broken by an unproven Chaquopy/pyswisseph toolchain. Flip it
  // on only after the feasibility spike passes (docs/OFFLINE_SPIKE.md).
  if (!process.env.ASTROVA_OFFLINE) {
    return config;
  }
  config = withPythonPayload(config);
  config = withChaquopyBuildscript(config);
  config = withChaquopySettings(config);
  config = withChaquopyApp(config);
  config = withArchitecturesRestrictedToWheelAbi(config);
  return config;
};
