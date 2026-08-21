# Building the `pyswisseph` Android wheel for Chaquopy

This is the one missing piece for a fully-offline Android build. You do it
**once**; after that every `eas build --profile offline` just installs the wheel.

## Why this is needed

The offline EAS build (profile `offline`) got all the way to installing Python
packages and then failed with:

```
Building wheel for pyswisseph (setup.py): finished with status 'error'
building 'swisseph' extension
error: CCompiler.compile: Chaquopy cannot compile native code
```

Everything else worked — the native module, the config plugin, Swiss Ephemeris
data staging, Chaquopy itself. The only problem: `pyswisseph` ships as a source
tarball with a C extension, and **Chaquopy has no C compiler in its pip
pipeline**. It can only install a package that already has a compatible prebuilt
wheel, and no `pyswisseph` wheel exists in Chaquopy's package index.

So we build that wheel ourselves using **Chaquopy's own build system**, which
guarantees the wheel matches Chaquopy's target Python ABI. `pyswisseph` bundles
the Swiss Ephemeris C sources (no third-party native deps), which makes it a
good candidate for this.

## What you need

Either is fine:

- **Docker** (recommended — Docker Desktop on Windows/macOS, or Docker on Linux).
  You don't have to touch the Android NDK yourself.
- **A Linux machine/WSL2** with the Android SDK + NDK and a Chaquopy checkout, if
  you'd rather not use Docker.

Network access is required *during the build* (it downloads the NDK, the
Chaquopy build system, and the `pyswisseph` sdist). This is unrelated to the app
being offline at runtime — the wheel is baked into the APK.

## Confirmed build values (Chaquopy 15.0.1)

These were verified directly from the Chaquopy 15.0.1 checkout, and are baked in
as Dockerfile defaults — you don't need to pass anything. They're listed so you
can re-confirm if you ever bump `CHAQUOPY_REF`:

| Value | Value for 15.0.1 | Source of truth |
|---|---|---|
| Python version | `3.12` | Runtime pins Python **3.12.1** (`Common.java` `PYTHON_VERSIONS`); the failed EAS log also used `python3.12`. |
| ABI | `arm64-v8a` | `ABI_FILTERS` in `plugins/withAstrovaChaquopy.js`. |
| Chaquopy version | `15.0.1` | `CHAQUOPY_VERSION` in the same plugin. |
| Wheel-build NDK | `22.1.7171670` | **Not the app NDK.** `build-wheel.py` sources `target/build-common.sh`, which hard-codes `ndk_version=22.1.7171670` (Chaquopy stays on NDK 22 for gfortran compatibility). The app/runtime NDK in `product/runtime/build.gradle` is a different, newer version — don't use that one here. |
| Target Python | `3.12.1-0` | `Common.java` maps `3.12.1` → build `0`. The Dockerfile downloads exactly this target from Maven Central via Chaquopy's `download-target.sh`, so `build-wheel.py`'s `find_target` links against the right CPython. |

> If you bump `CHAQUOPY_REF`, re-read `target/build-common.sh` (`ndk_version=`) and
> `product/buildSrc/.../Common.java` (`PYTHON_VERSIONS`) in that ref, and pass the
> new values as `--build-arg ANDROID_NDK_VERSION=…` / `--build-arg CHAQUOPY_TARGET_VERSION=…`.

## Steps (Docker path)

The Dockerfile defaults are already correct for Chaquopy 15.0.1, so no build args
are needed. The image build takes roughly 10–15 min the first time (it downloads
the Android SDK, NDK 22, the Chaquopy checkout, and the target CPython).

```bash
cd apps/mobile/native/pyswisseph-wheel

# 1. Build the image (defaults are correct for Chaquopy 15.0.1).
docker build -t astrova-pyswisseph-wheel .

# 2. Run it — compiles pyswisseph and drops the wheel into ./out
mkdir -p out
docker run --rm -v "${PWD}/out:/out" astrova-pyswisseph-wheel
#   Windows PowerShell: the same "${PWD}/out:/out" works in Docker Desktop.

# 3. Move the wheel into the folder the config plugin reads, and commit it.
cp out/pyswisseph-*.whl ../wheels/
git add ../wheels/pyswisseph-*.whl
```

You should end up with something like
`apps/mobile/native/wheels/pyswisseph-2.10.3.2-cp312-cp312-android_21_arm64_v8a.whl`.
The `cp312` and `arm64_v8a` tags must match your Python/ABI.

## Then build the app

```bash
cd apps/mobile
eas build --profile offline --platform android
```

This time the config plugin copies the wheel into the generated project and adds
`pip { options "--find-links", "<...>/app/wheels" }`, so Chaquopy installs your
prebuilt `pyswisseph` instead of trying to compile it. Install the APK and verify
in airplane mode (see `../../docs/OFFLINE_ENGINE.md`).

## How consumption works (so you can debug it)

- `plugins/withAstrovaChaquopy.js` → `withPythonPayload` copies every `*.whl`
  from `native/wheels/` into `android/app/wheels/` during prebuild.
- `withChaquopyApp` adds `options "--find-links", "<abs path to app/wheels>"`
  ahead of `install "pyswisseph==2.10.3.2"`. pip prefers the local compatible
  wheel over the (uncompilable) sdist.
- If `native/wheels/` is empty, prebuild prints a warning and the pip step fails
  as before — that's your signal the wheel is missing.

## Troubleshooting

**`build-wheel.py` not found / different flags.** Chaquopy's build layout can
change between versions. The container prints `build-wheel.py --help` before
building; if the flags differ from `--python/--abi`, edit `build-wheel.sh` to
match. If the script lives elsewhere, set `CHAQUOPY_PYPI` to the dir containing
it.

**NDK version mismatch** (errors about the toolchain or a missing NDK). This is
the most common failure. Find the NDK version your Chaquopy ref expects and
rebuild the image with `--build-arg ANDROID_NDK_VERSION=<that version>`.

**Recipe schema rejected.** If `build-wheel.py` complains about
`packages/pyswisseph/meta.yaml`, open an existing small native recipe in the same
checkout (`server/pypi/packages/`) and copy its shape into our `meta.yaml`,
keeping `version: "2.10.3.2"`.

**sqlite3 linkage.** `pyswisseph`'s `setup.py` probes for `libsqlite3` (you'll
see "pkg-config has found libsqlite3-dev"). The core extension uses the bundled
"internal libswe" and doesn't need external sqlite. If the build fails trying to
link sqlite for the target, add a patch to force the sqlite-free build: create
`recipe/pyswisseph/patches/no-sqlite.patch` against `setup.py` (remove the
sqlite `libraries`/`define_macros` entries) and reference it per the Chaquopy
recipe patch convention, then rebuild the image.

**Wrong Python/ABI tag on the wheel.** If the app still fails to find the wheel,
its tags don't match the runtime. Rebuild with `PY_VER`/`ABI` matching the table
above (pass as `-e PY_VER=3.12 -e ABI=arm64-v8a` on `docker run`, or edit the
Dockerfile ARGs).

**Emulator (x86_64).** To also run on an x86_64 emulator, build a second wheel
with `ABI=x86_64`, drop it in `native/wheels/`, and add `"x86_64"` to
`ABI_FILTERS` in the plugin.
