# Astrova mobile app

The Astrova client — an [Expo](https://expo.dev) + React Native app written in
TypeScript. It lets you create a birth profile, calculate its Vedic chart, read
the resulting report, and reopen saved charts later.

It is **local‑first by design**:

- **Your data lives on the device.** Profiles, saved charts, generated reports,
  and preferences are persisted in on‑device storage. There is no account, no
  login, and no cloud database — nothing is uploaded.
- **The API is contacted only to calculate.** When a chart needs computing, the
  app calls the stateless [`apps/api`](../api/README.md) service, validates the
  returned report against the shared [`@astrova/core`](../../packages/core/README.md)
  contract, and stores that report locally. Listing and reopening saved charts
  makes no network call at all.
- **The app never invents astrology.** It computes nothing itself; it renders
  what the engine produced and simply omits anything a report doesn't contain.
  This mirrors the whole‑system rule: *calculate precisely, never fabricate.*

> This stage delivers the app **foundation** and the **minimum screens** —
> create a profile, calculate a chart, view the report, and reopen saved charts.
> It deliberately adds no features beyond that, and no authentication or cloud
> persistence.

## Prerequisites

- **Node.js ≥ 22.6.0** (see the root `package.json` `engines` field).
- **npm** (the repo uses npm workspaces; install from the repo root so the
  workspace symlinks are created).
- A way to run the app: the **Expo Go** app on a physical phone, or an
  **Android emulator / iOS simulator**. On Windows, iOS simulators are not
  available, so use Expo Go on a device or an Android emulator.
- A running **Astrova API** to calculate against — see
  [`apps/api/README.md`](../api/README.md).

## Quick start (Windows)

Run everything from the **repository root** (`astronova/`), not from this
folder, so npm resolves the workspace packages correctly.

```bat
:: 1. Install all workspace dependencies (root, apps/mobile, packages/core)
npm install

:: 2. Start the API in a separate terminal (from apps/api) so there is
::    something to calculate against — see apps/api/README.md
::    e.g.  uvicorn app.main:app --reload --host 0.0.0.0

:: 3. Start the mobile app (Expo dev server + Metro bundler)
npm run mobile
```

`npm run mobile` opens the Expo dev tools. From there press **a** for an Android
emulator, or scan the QR code with **Expo Go** on a physical device. You can
also start a platform directly:

```bat
npm run mobile:android    :: build/run on a connected device or emulator
npm run mobile:ios        :: macOS only
```

### Type‑checking

There is no compiled build step for the app — Metro/Babel transform TypeScript
at bundle time — so type safety is enforced by a separate check:

```bat
npm run mobile:typecheck  :: from the repo root  (tsc --noEmit)
```

The app's `tsconfig.json` is `noEmit` and consumes `@astrova/core` straight from
its TypeScript source, so a type error in the shared contract surfaces here too.

### If Expo complains about dependency versions

Expo pins specific versions of its native packages per SDK. To reconcile them:

```bat
cd apps\mobile
npm run reconcile         :: expo install --fix
npm run doctor            :: npx expo-doctor  (optional health check)
```

## Pointing the app at the API

The app ships with a default API address in [`app.json`](app.json) under
`extra.apiBaseUrl` (`http://127.0.0.1:8000`). You can change the address at
runtime on the **Settings** tab; the override is saved locally and there is a
**Test** button that probes `GET /health` before you commit to it.

**Physical devices need your computer's LAN address, not localhost.** From a
phone, `127.0.0.1` / `localhost` refers to the phone itself, so it will never
reach the API on your computer. Instead:

1. Start the API bound to all interfaces, e.g.
   `uvicorn app.main:app --reload --host 0.0.0.0`.
2. Find your computer's LAN IP (`ipconfig` on Windows → the IPv4 address, often
   `192.168.x.x`).
3. On the phone, open **Settings** in the app and set the API base URL to
   `http://192.168.x.x:8000`, then press **Test**.
4. Make sure the phone and computer are on the **same network** and that a
   firewall isn't blocking the API port.

Android emulators reach the host machine via `http://10.0.2.2:8000`; the iOS
simulator can use `http://127.0.0.1:8000` directly.

## Build a standalone Android APK (local, offline)

You can build an installable `.apk` on your own machine — no Expo account and no
cloud service — with a prebuild + Gradle flow.

**One-time toolchain setup (Windows):**

1. Install **Android Studio**. In its SDK Manager, install the **Android SDK
   Platform** Expo targets (**Platform 35 or newer** — run `npx expo-doctor` to
   confirm the exact API level), **platform-tools**, and **build-tools**, and
   accept the SDK licenses.
2. Install / use **JDK 17** (Android Studio bundles one at
   `…\Android\Android Studio\jbr`). Expo SDK 54 / React Native 0.81 use JDK 17.
3. Set environment variables (then restart the terminal):
   - `ANDROID_HOME` → `C:\Users\<you>\AppData\Local\Android\Sdk`
   - `JAVA_HOME` → your JDK 17 path (e.g. `C:\Program Files\Android\Android Studio\jbr`)
   - add `%ANDROID_HOME%\platform-tools` to `PATH` (for `adb`)

**Build (from `apps/mobile`):**

```bat
:: 1. add the cleartext-HTTP build plugin (already referenced in app.json).
::    expo install picks the version matching the SDK.
npx expo install expo-build-properties

:: 2. generate the native android/ project from app.json
npx expo prebuild --platform android --clean

:: 3. build a self-contained release APK
cd android
.\gradlew assembleRelease
```

The APK is written to:

```
apps\mobile\android\app\build\outputs\apk\release\app-release.apk
```

`assembleRelease` bundles the JS into the APK (so it runs without a Metro dev
server) and, by default, signs it with the debug key — fine for sideloading onto
your own phone, but not for the Play Store (that needs a real release keystore).

**Install on the phone:**

- With USB debugging on and the phone connected: `adb install -r app-release.apk`.
- Or copy the `.apk` to the phone and open it, allowing "install unknown apps".

**Then point it at your API.** A standalone build is subject to Android's
cleartext rules, which is why `app.json` enables `usesCleartextTraffic` via
`expo-build-properties` — without it the release app cannot reach a plain
`http://` server. After installing, open **Settings** in the app and set the API
base URL to your computer's LAN address (e.g. `http://192.168.1.20:8000`), start
the API with `--host 0.0.0.0`, keep the phone on the same Wi‑Fi, and allow the
API port through your firewall. (`usesCleartextTraffic` is enabled globally for
LAN convenience; a production app would use HTTPS instead.)

The generated `android/` folder is disposable — re-running `expo prebuild`
regenerates it from `app.json`, so you don't commit it.

## The four screens

| Screen | Route | What it does |
| --- | --- | --- |
| **Charts** (home) | `app/(tabs)/index.tsx` | Lists saved charts from local storage; tap to open, long‑press to delete. Reads only the device — no network. |
| **New chart** | `app/profile/new.tsx` | Birth‑data form → calls the API to calculate → validates the report → saves the profile + report locally → opens the chart. |
| **Chart** | `app/chart/[id].tsx` | Loads a saved report from storage and renders it read‑only via `ReportView`. |
| **Settings** | `app/(tabs)/settings.tsx` | Edit/test the API base URL; explains that all data stays on the device. |

Routing is file‑based via **Expo Router**: `app/_layout.tsx` sets up the root
stack (with a font‑loading splash), `app/(tabs)/_layout.tsx` defines the tab bar,
and `app/+not-found.tsx` catches unknown paths.

## Architecture

The app is layered so that each layer depends only on the interface of the one
below it. Persistence is isolated behind two seams specifically so it can be
replaced with cloud sync later **without touching the UI**.

```
Screens (app/**)                 Expo Router routes — pure presentation
   │  use hooks from
Stores (src/stores)              React Context: Preferences, Profiles, Charts
   │  call
Repositories (src/repositories)  interfaces: Profile/Chart/Preferences repos
   │  read/write through
StorageDriver (src/storage)      tiny async key/value contract
   │  implemented by
AsyncStorage (device)            @react-native-async-storage/async-storage

Calculation is orthogonal:
Screens → useCreateChart (src/features/chart) → API client (src/api)
        → POST /api/v1/charts → validateReport (@astrova/core) → saved locally
```

### The persistence swap seam

There are two clean places to change how data is stored, and **nothing above
them changes**:

- **`StorageDriver`** (`src/storage/StorageDriver.ts`) is a minimal async
  key/value contract (`getItem`, `setItem`, `removeItem`, batched variants).
  Repositories are written only against this interface. Today it's backed by
  `AsyncStorageDriver`; swapping to SQLite, MMKV, or an encrypted store means
  writing one new driver. A `MemoryStorageDriver` already exists for tests.
- **The repository interfaces** (`src/repositories/types.ts`) —
  `ProfileRepository`, `ChartRepository`, `PreferencesRepository` — describe
  *what* persistence operations exist, never *how*. A cloud‑sync backend can
  implement these same interfaces (talking to REST/GraphQL, resolving
  conflicts, caching) and be injected in place of the local ones.

Both are bound in exactly one place — the **factory**
(`src/repositories/factory.ts`):

```ts
// today: local repositories over on-device AsyncStorage
export function createDefaultRepositories(): Repositories {
  return createLocalRepositories(new AsyncStorageDriver());
}
```

To move to the cloud you change this single function (or provide a different
`Repositories` implementation to `RepositoryProvider`). Stores and screens are
unaffected because they depend on the interfaces, not the implementation.

### What the app reuses vs. owns

- **Reused from `@astrova/core`:** the report types and the runtime
  `validateReport` used to check every calculated report before it's trusted or
  saved. The mobile app imports the contract from source; it does not redefine
  or fork it.
- **The engine and its report contract are not modified.** The app is a client
  and a renderer; all astronomy lives in the engine behind the API.

## Project structure

```
apps/mobile/
├── app/                     Expo Router routes (the screens)
│   ├── _layout.tsx              root stack + font splash + providers
│   ├── (tabs)/                  tab navigator: index (Charts), settings
│   ├── profile/new.tsx          create-profile + calculate flow
│   ├── chart/[id].tsx           saved-report viewer
│   └── +not-found.tsx
├── src/
│   ├── api/                 stateless API client, config, typed errors, provider
│   ├── components/          themed UI kit (Screen, Card, Text, Input, …)
│   ├── contract/            re-exports @astrova/core + local request types
│   ├── features/
│   │   ├── chart/               useCreateChart (calculate → save orchestration)
│   │   └── report/              ReportView + defensive, display-only readers
│   ├── models/              app-side types (Profile, ChartRecord, Preferences)
│   ├── repositories/        repository interfaces + local impls + factory   ← swap seam
│   ├── storage/             StorageDriver interface + AsyncStorage/Memory drivers ← swap seam
│   ├── stores/              React Context stores wiring repositories to the UI
│   ├── theme/               "Celestial dark" tokens, typography, fonts
│   └── utils/               id, validation, zodiac, color helpers
├── app.json                 Expo config (scheme, dark UI, extra.apiBaseUrl)
├── metro.config.js          monorepo-aware Metro (watches the workspace root)
├── tsconfig.json            strict; paths for @/* and @astrova/core source
└── package.json
```

## Constraints honored (this phase)

- Local device storage for all user data; **no** backend/cloud database,
  Firebase, Supabase, Mongo, Postgres, or Redis.
- The API stays **stateless** and is used **only** for calculation.
- Storage sits behind a repository/interface seam so cloud sync can be added
  later without rewriting the UI.
- No authentication and no cloud persistence.
- The deterministic engine and its report contract are untouched;
  `@astrova/core` is reused rather than duplicated.
- Foundation plus the four minimum screens only — no invented features.
