# Reproducible Linux environment for building the pyswisseph Android wheel for
# Chaquopy. You build the IMAGE once, then run a container to produce the wheel.
# This exists so you don't have to hand-install the Android SDK/NDK on Windows —
# Docker Desktop (or any Docker host / WSL2) is enough.
#
#   cd apps/mobile/native/pyswisseph-wheel
#   docker build -t astrova-pyswisseph-wheel .
#   docker run --rm -v "${PWD}/out:/out" astrova-pyswisseph-wheel
#   # -> wheel appears in ./out ; then copy it to apps/mobile/native/wheels/
#
# Everything version-sensitive is an ARG so you can override without editing.
# If you bump Chaquopy, also match its wheel-build NDK (see the NDK note below):
#   docker build --build-arg CHAQUOPY_REF=16.0.0 \
#                --build-arg ANDROID_NDK_VERSION=<ndk_version from that ref's target/build-common.sh> \
#                --build-arg CHAQUOPY_TARGET_VERSION=<3.x.y-N from that ref's Common.java> \
#                -t astrova-pyswisseph-wheel .

FROM ubuntu:22.04

ARG DEBIAN_FRONTEND=noninteractive

# Host toolchain: a JDK (for the Android SDK tools), host Python (drives the
# build), git + download/extract utilities, and a C toolchain for the host side.
# `patch` + `patchelf` are required by Chaquopy's build-wheel (server/pypi/README).
# `software-properties-common` is needed to add the deadsnakes PPA below.
RUN apt-get update && apt-get install -y --no-install-recommends \
      openjdk-17-jdk-headless \
      python3 python3-pip python3-venv python3-dev \
      git wget curl unzip xz-utils build-essential pkg-config ca-certificates \
      patch patchelf software-properties-common gnupg \
    && rm -rf /var/lib/apt/lists/*

# Host Python 3.12 — build-wheel.py creates the target build/bootstrap venvs with
# `python3.12` (this Chaquopy ref pins Python 3.12.1; see Common.java). build-wheel.py
# ITSELF runs under the default python3 (3.10) with the requirements.txt installed
# below; only the *target* venv needs a real python3.12 on PATH. deadsnakes provides
# it on Ubuntu 22.04.
RUN add-apt-repository -y ppa:deadsnakes/ppa \
  && apt-get update && apt-get install -y --no-install-recommends \
       python3.12 python3.12-venv python3.12-dev \
  && rm -rf /var/lib/apt/lists/* \
  && python3.12 --version

# ── Android SDK command-line tools + NDK ─────────────────────────────────────
# CONFIRMED for CHAQUOPY_REF 15.0.1: build-wheel.py builds package C extensions
# by sourcing target/build-common.sh, which hard-codes `ndk_version=22.1.7171670`
# (Chaquopy stays on NDK 22 because the gfortran build it uses isn't compatible
# with NDK 23+). This is NOT the app/runtime NDK (product/runtime/build.gradle
# uses 26.1.10909125) — the wheel build specifically needs 22.1.7171670. If you
# bump CHAQUOPY_REF, re-check `ndk_version` in target/build-common.sh of that ref
# and pass --build-arg ANDROID_NDK_VERSION=... to match.
ENV ANDROID_SDK_ROOT=/opt/android-sdk
ENV ANDROID_HOME=/opt/android-sdk
ARG ANDROID_CMDLINE_TOOLS=11076708_latest
ARG ANDROID_NDK_VERSION=22.1.7171670
ARG ANDROID_BUILD_TOOLS=34.0.0
ARG ANDROID_PLATFORM=android-34

RUN mkdir -p ${ANDROID_SDK_ROOT}/cmdline-tools \
  && wget -q "https://dl.google.com/android/repository/commandlinetools-linux-${ANDROID_CMDLINE_TOOLS}.zip" -O /tmp/cmdtools.zip \
  && unzip -q /tmp/cmdtools.zip -d ${ANDROID_SDK_ROOT}/cmdline-tools \
  && mv ${ANDROID_SDK_ROOT}/cmdline-tools/cmdline-tools ${ANDROID_SDK_ROOT}/cmdline-tools/latest \
  && rm /tmp/cmdtools.zip
ENV PATH=${PATH}:${ANDROID_SDK_ROOT}/cmdline-tools/latest/bin:${ANDROID_SDK_ROOT}/platform-tools

RUN yes | sdkmanager --licenses >/dev/null 2>&1 || true \
  && sdkmanager --install \
       "platform-tools" \
       "platforms;${ANDROID_PLATFORM}" \
       "build-tools;${ANDROID_BUILD_TOOLS}" \
       "ndk;${ANDROID_NDK_VERSION}" >/dev/null
ENV ANDROID_NDK_ROOT=${ANDROID_SDK_ROOT}/ndk/${ANDROID_NDK_VERSION}
ENV ANDROID_NDK_HOME=${ANDROID_SDK_ROOT}/ndk/${ANDROID_NDK_VERSION}

# ── Chaquopy build system ────────────────────────────────────────────────────
# The authoritative build-wheel.py + dozens of example recipes live here. We try
# the tagged release matching your runtime Chaquopy, then fall back to default.
ARG CHAQUOPY_REF=15.0.1
RUN git clone --depth 1 --branch "${CHAQUOPY_REF}" https://github.com/chaquo/chaquopy /opt/chaquopy \
  || git clone --depth 1 --branch "v${CHAQUOPY_REF}" https://github.com/chaquo/chaquopy /opt/chaquopy \
  || git clone --depth 1 https://github.com/chaquo/chaquopy /opt/chaquopy

RUN python3 -m pip install --no-cache-dir --upgrade pip wheel setuptools

# Install the build system's own Python requirements if it ships any.
RUN if [ -f /opt/chaquopy/server/pypi/requirements.txt ]; then \
      python3 -m pip install --no-cache-dir -r /opt/chaquopy/server/pypi/requirements.txt ; \
    fi

# ── Android "target" Python (REQUIRED — build-wheel.py's find_target reads it) ─
# build-wheel.py links the extension against Chaquopy's prebuilt Android CPython,
# which it expects at maven/com/chaquo/python/target/<ver>/target-<ver>-<abi>.zip
# (relative to server/pypi). This is NOT in the git clone. Chaquopy ships
# target/download-target.sh, which fetches every ABI zip for a version from Maven
# Central (repo.maven.apache.org) using wget. This ref pins Python 3.12.1 build 0
# -> version dir "3.12.1-0" (product/buildSrc/.../Common.java PYTHON_VERSIONS).
# Download ONLY 3.12.1-0 so find_target's max() can't pick a newer, mismatched
# target. download-target.sh requires the destination NOT to pre-exist (it mkdirs).
ARG CHAQUOPY_TARGET_VERSION=3.12.1-0
RUN /opt/chaquopy/target/download-target.sh \
      "/opt/chaquopy/maven/com/chaquo/python/target/${CHAQUOPY_TARGET_VERSION}" \
  && ls -la "/opt/chaquopy/maven/com/chaquo/python/target/${CHAQUOPY_TARGET_VERSION}"

WORKDIR /opt/chaquopy/server/pypi

# Our recipe + the orchestration entrypoint.
COPY recipe/pyswisseph /opt/chaquopy/server/pypi/packages/pyswisseph
COPY build-wheel.sh /usr/local/bin/astrova-build-wheel.sh
RUN chmod +x /usr/local/bin/astrova-build-wheel.sh

VOLUME /out
CMD ["/usr/local/bin/astrova-build-wheel.sh"]
