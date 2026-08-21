# Deploying the Astrova calculation API to a free host

This guide puts the **stateless** Astrova calculation API on an always‑on host so
your phone can calculate charts without you starting anything on your computer.
You do this **once**; afterwards you point the app at one HTTPS URL and forget it.

**What gets deployed:** only the calculator (`apps/api` over the
`services/ephemeris` engine, with the Swiss Ephemeris `.se1` files baked in).
Nothing is stored server‑side — no database, no accounts, no disk. Your profiles,
charts, and reports still live only on the phone. The host just runs the math and
returns it, exactly like the local API does today.

Everything here uses free tiers. The example host is **Render** (genuinely free
web tier, deploys straight from a Git repo, gives you HTTPS). Because the deploy
is just a `Dockerfile`, the same repo also works on Railway, Fly.io, Google Cloud
Run, or any VPS if you ever want to move.

---

## What's already set up for you

Three files were added at the repo root:

- **`Dockerfile`** — builds the API image: installs the engine + web deps,
  copies the engine/API/ephemeris data preserving the monorepo layout, runs the
  engine in real Swiss Ephemeris (`swieph`) mode, and starts
  `uvicorn app.main:app` on the port the host provides (`$PORT`).
- **`.dockerignore`** — keeps the mobile app, `node_modules`, and Git cruft out
  of the image (but deliberately **keeps** `ephe/`).
- **`render.yaml`** — a Render Blueprint so the service provisions itself with
  the right environment variables and a `/health` check.

---

## Prerequisites (all free)

- **Git** installed (you already have a repo — there's a `.git` folder).
- A **GitHub** account (github.com) — we'll push to a **private** repo.
- A **Render** account (render.com) — sign in with GitHub.

---

## Step 1 — Bundle the Swiss Ephemeris data into the repo

The two `.se1` data files are Git‑ignored by default, but the host builds from
Git, so they must be tracked or the engine will hard‑fail (it refuses to
fabricate). They're tiny (~1.8 MB total) and are the exact files already verified
on your machine, so force‑add them:

```powershell
# from the repo root: C:\Users\Yogesh Kumar\OneDrive\Documents\Desktop\astronova
git add -f ephe/sepl_18.se1 ephe/semo_18.se1
```

> These files are freely redistributable, but because a commercial Astrova may
> need the Swiss Ephemeris Professional License, keep the GitHub repo **private**
> (Step 2). That's the safe default.

## Step 2 — Push to a private GitHub repo

Stage the new deploy files and commit:

```powershell
git add Dockerfile .dockerignore render.yaml DEPLOY.md
git commit -m "Add stateless API deploy (Docker + Render blueprint)"
```

Create an **empty private repo** on GitHub (github.com → New repository → set it
to **Private** → do NOT add a README/.gitignore) named e.g. `astronova`. Then
connect and push (replace `<you>` with your GitHub username):

```powershell
git branch -M main
git remote add origin https://github.com/<you>/astronova.git
git push -u origin main
```

If `git remote add origin` says the remote already exists, use
`git remote set-url origin https://github.com/<you>/astronova.git` instead.

## Step 3 — Deploy on Render

1. Go to **dashboard.render.com** and sign in with GitHub.
2. Click **New → Blueprint**.
3. Select your **`astronova`** repo and approve access if prompted. Render finds
   `render.yaml` automatically and shows a service called **`astrova-api`**.
4. Click **Apply**. Render builds the Dockerfile and deploys. The first build
   takes a few minutes (it compiles/install the dependencies once).
5. When it's live, open the service and copy its URL — it looks like
   **`https://astrova-api.onrender.com`** (yours may have a random suffix).

> No Blueprint? You can also do **New → Web Service → Docker** on the same repo;
> set the environment variables from `render.yaml` (`ASTROVA_EPHEMERIS_MODE=swieph`,
> `ASTROVA_EPHE_PATH=/app/ephe`) and health check path `/health`.

## Step 4 — Confirm it works

Open these in a browser (or use `curl`):

- **Health:** `https://<your-service>.onrender.com/health` → `{"status":"ok"}`
- **Interactive docs:** `https://<your-service>.onrender.com/docs` — expand
  `POST /api/v1/charts`, click **Try it out**, and send the sample body.

From the terminal, a real calculation looks like this:

```powershell
curl -X POST "https://<your-service>.onrender.com/api/v1/charts" ^
  -H "Content-Type: application/json" ^
  -d "{\"birth\":{\"year\":1990,\"month\":1,\"day\":1,\"hour\":12,\"minute\":0,\"second\":0,\"latitude\":28.6139,\"longitude\":77.2090,\"iana_timezone\":\"Asia/Kolkata\",\"time_accuracy\":\"exact\",\"place_label\":\"New Delhi, India\"}}"
```

A large JSON report envelope (`report_version`, `conventions`, `chart`,
`sections`, `highlights`, `verification`) means the engine is calculating with
real Swiss Ephemeris data. 

## Step 5 — Point the app at the hosted API

**Quickest (no rebuild):** open the app → **Settings** → set the API base URL to
your `https://<your-service>.onrender.com` URL → press **Test**. Done — the app
now calculates against the cloud, computer off or on, anywhere with internet.

**Permanent default (survives reinstalls):** edit
`apps/mobile/app.json` → `extra.apiBaseUrl` to your Render URL, then rebuild the
APK (`eas build -p android --profile preview`). New installs then point at the
cloud automatically with nothing to type.

You do **not** need `usesCleartextTraffic` for this — the host serves HTTPS, which
the app allows by default. (Cleartext was only needed for the plain‑`http://` LAN
setup.)

---

## Good to know

- **Free‑tier cold starts.** Render's free web service spins down after ~15
  minutes idle and cold‑starts on the next request (~30–60s). So the *first*
  chart you calculate after a quiet spell may take up to a minute; calculations
  right after are fast. If that ever bothers you, a paid instance (or a small
  uptime pinger hitting `/health`) keeps it warm — not needed for personal use.
- **Redeploying.** Any `git push` to `main` triggers an automatic rebuild
  (`autoDeploy: true`). You won't need to, since the calculator rarely changes.
- **Updating ephemeris coverage.** The bundled files cover 1800–2399 CE. That's
  ample for birth charts; no action needed unless you calculate outside it.
- **Constraints honored.** The API stays stateless (no DB, no auth, nothing
  stored); all persistence remains on the device; the engine and its report
  contract are untouched — this is the same calculator, just reachable from a
  stable URL.
- **Other hosts.** Because it's a plain Dockerfile, Railway (`New → Deploy from
  repo`), Fly.io (`fly launch`), and Google Cloud Run (`gcloud run deploy
  --source .`) all work the same way; set the same two `ASTROVA_*` env vars.
