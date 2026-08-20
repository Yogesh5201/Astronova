#!/usr/bin/env bash
#
# Build the pyswisseph Android wheel with Chaquopy's build system and copy it to
# /out. Runs inside the Docker image (default CMD), but also works on any Linux
# host that has the same environment (Android SDK/NDK + a Chaquopy checkout).
#
# Override the target with env vars:
#   PY_VER=3.12  ABI=arm64-v8a  PKG=pyswisseph  CHAQUOPY_PYPI=/opt/chaquopy/server/pypi
#
# The target Python and ABI MUST match what your app's Chaquopy uses at runtime.
# From the failed EAS build we observed: Python 3.12, ABI arm64-v8a. If you also
# want to run the app on an x86_64 emulator, build a second wheel with ABI=x86_64
# and add "x86_64" to ABI_FILTERS in plugins/withAstrovaChaquopy.js.

set -euo pipefail

PY_VER="${PY_VER:-3.12}"
ABI="${ABI:-arm64-v8a}"
PKG="${PKG:-pyswisseph}"
CHAQUOPY_PYPI="${CHAQUOPY_PYPI:-/opt/chaquopy/server/pypi}"
OUT_DIR="${OUT_DIR:-/out}"

echo "=============================================================="
echo " Building ${PKG} wheel"
echo "   Python : ${PY_VER}"
echo "   ABI    : ${ABI}"
echo "   Chaquopy build system: ${CHAQUOPY_PYPI}"
echo "=============================================================="

cd "${CHAQUOPY_PYPI}"

if [ ! -f build-wheel.py ]; then
  echo "ERROR: build-wheel.py not found in ${CHAQUOPY_PYPI}." >&2
  echo "The Chaquopy layout may have changed for this ref. Inspect the checkout:" >&2
  echo "  find /opt/chaquopy -name build-wheel.py" >&2
  echo "and set CHAQUOPY_PYPI to the directory that contains it." >&2
  exit 2
fi

if [ ! -d "packages/${PKG}" ]; then
  echo "ERROR: recipe packages/${PKG} is missing (should have been COPYed in)." >&2
  exit 2
fi

echo ">> build-wheel.py --help (for reference / flag confirmation):"
python3 build-wheel.py --help || true
echo "--------------------------------------------------------------"

# The documented invocation. If your checkout uses different flag names, the
# --help output above shows the truth; adjust here to match.
echo ">> Building ..."
python3 build-wheel.py --python "${PY_VER}" --abi "${ABI}" "${PKG}"

echo ">> Collecting wheel(s) ..."
mkdir -p "${OUT_DIR}"
found=0
# Chaquopy writes the FINAL, fixed-up Android wheel to dist/<pkg>/ — rpath removed,
# stripped, retagged "android_<api>_<abi>". The build tree ALSO leaves an
# INTERMEDIATE, pre-fixup wheel tagged "linux_<arch>" under
# packages/<pkg>/build/.../src/dist/. That intermediate must NEVER ship (unstripped,
# wrong platform tag, would just be dead weight in the APK/repo). So we collect only
# wheels whose platform tag is android_*, preferring Chaquopy's dist/ output dir and
# falling back to a repo-wide search that is still android-only.
for dir in "${CHAQUOPY_PYPI}/dist/${PKG}" "${CHAQUOPY_PYPI}"; do
  [ -d "${dir}" ] || continue
  while IFS= read -r whl; do
    cp -v "${whl}" "${OUT_DIR}/"
    found=1
  done < <(find "${dir}" -name "${PKG}-*-android_*.whl" 2>/dev/null)
  [ "${found}" -eq 1 ] && break
done

if [ "${found}" -eq 0 ]; then
  echo "ERROR: no ${PKG}-*-android_*.whl was produced. Scroll up for the compiler error." >&2
  echo "Common causes: wrong NDK version, or sqlite3 linkage (see README)." >&2
  echo "(If a wheel built but only as linux_<arch>, Chaquopy's fix-up step didn't run.)" >&2
  exit 1
fi

echo "=============================================================="
echo " Done. Wheel(s) in ${OUT_DIR}:"
ls -la "${OUT_DIR}"
echo ""
echo " Next: copy the .whl to  apps/mobile/native/wheels/  and commit it,"
echo " then run:  eas build --profile offline --platform android"
echo "=============================================================="
