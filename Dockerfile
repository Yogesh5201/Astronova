# syntax=docker/dockerfile:1
#
# Astrova calculation API — a stateless Swiss Ephemeris service.
#
# Packages the FastAPI wrapper (apps/api) over the deterministic astrology
# engine (services/ephemeris), with the official Swiss Ephemeris .se1 data
# files baked in so the engine runs in REAL `swieph` mode (never the Moshier
# fallback). Nothing is stored server-side: the mobile app keeps all user data
# on the device, and this image is purely a calculator it can call.
#
# Works on any Docker host (Render, Railway, Fly.io, Cloud Run, a VPS, …). The
# host injects the port to listen on via $PORT and terminates HTTPS in front.

FROM python:3.12-slim

# pyswisseph is a C extension. Prebuilt wheels exist for most platforms, but
# build-essential guarantees it can still compile from source if none matches.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 1) Dependencies first, for good layer caching. apps/api/requirements.txt pulls
#    in the engine's own requirements via a relative "-r ../../services/…", so
#    BOTH requirements files must exist before pip runs.
COPY apps/api/requirements.txt apps/api/requirements.txt
COPY services/ephemeris/requirements.txt services/ephemeris/requirements.txt
RUN pip install --no-cache-dir -r apps/api/requirements.txt

# 2) The engine, the API, and the Swiss Ephemeris data. The engine bridge finds
#    the engine by walking parent dirs for services/ephemeris/astrova_ephemeris,
#    so the monorepo's relative layout is preserved exactly here.
COPY services/ephemeris/ services/ephemeris/
COPY apps/api/ apps/api/
COPY ephe/ ephe/

# 3) Engine configuration: REAL Swiss Ephemeris, pointed at the bundled files.
#    In swieph mode the engine hard-fails if this folder is missing — precisely
#    the integrity behavior we want (calculate exactly, never fabricate).
ENV ASTROVA_EPHEMERIS_MODE=swieph \
    ASTROVA_EPHE_PATH=/app/ephe \
    PYTHONPATH=/app/apps/api \
    PYTHONUNBUFFERED=1

# The web process. $PORT is provided by the host; default 8000 for `docker run`.
# uvicorn imports app.main:app (found via PYTHONPATH=/app/apps/api).
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
