# Deployment

Backend (FastAPI) on Render's free plan, frontend (Next.js) on Vercel. Both are
stateless - no database, no runtime writes to disk - so this is just two web services
pointed at each other by URL.

## 1. Push to GitHub

```powershell
git remote add origin https://github.com/<you>/jyotish-dashboard.git
git push -u origin master
```

## 2. Backend: create the Render service from `render.yaml`

1. In the [Render dashboard](https://dashboard.render.com), **New > Blueprint**, and
   pick this repo. Render reads `render.yaml` at the repo root and creates the
   `jyotish-dashboard-api` web service from it (Python runtime, free plan,
   `pip install -r backend/requirements.txt`, started with
   `python -m uvicorn backend.api.main:app --host 0.0.0.0 --port $PORT`, health-checked
   at `GET /health`).
2. `render.yaml` sets `EPHE_PATH` and `GEONAMES_DATA` for you (both point at the files
   already committed in `backend/data/`). It leaves **`ALLOWED_ORIGINS` for you to set**
   (`sync: false`) - on first deploy, set it to `http://localhost:3000` as a placeholder;
   you'll come back and set the real Vercel URL in step 4.
3. Deploy. Note the service URL Render gives you, e.g.
   `https://jyotish-dashboard-api.onrender.com` - the frontend needs it next.
4. Sanity-check it: `curl https://jyotish-dashboard-api.onrender.com/health` should
   return `{"status":"ok"}`, and `/docs` should load the Swagger UI.

**Free-plan cold starts**: Render's free web services spin down after ~15 minutes of
inactivity and take 30-60s to wake on the next request. The frontend already handles
this (see below) - no action needed here, just don't be surprised by it in testing.

## 3. Frontend: deploy to Vercel

1. In Vercel, **Add New > Project**, pick this repo.
2. Set **Root Directory** to `frontend` (this is a monorepo; Vercel needs to know the
   Next.js app isn't at the repo root).
3. Add an environment variable: `NEXT_PUBLIC_API_URL` = the Render URL from step 2
   (e.g. `https://jyotish-dashboard-api.onrender.com`, no trailing slash). This is a
   build-time variable (Next.js inlines `NEXT_PUBLIC_*` vars at build), so set it
   *before* the first deploy, or redeploy after adding/changing it.
4. Deploy. Note the Vercel URL, e.g. `https://jyotish-dashboard.vercel.app`.

## 4. Close the loop: lock down CORS

Go back to the Render service's **Environment** tab and set:

```
ALLOWED_ORIGINS=https://jyotish-dashboard.vercel.app
```

(comma-separate multiple origins, e.g. if you also keep a Vercel preview URL around:
`https://jyotish-dashboard.vercel.app,https://jyotish-dashboard-git-main-you.vercel.app`).
Save - Render redeploys automatically. The backend only sends
`Access-Control-Allow-Origin` for origins in this list, so skipping this step leaves
the deployed frontend blocked by the browser's CORS policy even though the API itself
is reachable.

## Updating GeoNames data later

The committed `backend/data/places.sqlite3` is a compact, derived file (see
`docs/METHODS.md`) - the raw GeoNames dump is never committed. To refresh it:

```powershell
# download cities15000.zip from https://download.geonames.org/export/dump/
# unzip it into backend/data/cities15000.txt, then:
python backend/scripts/build_places_db.py
git add backend/data/places.sqlite3
```

## Local development env vars

Copy `.env.example` -> `.env` (backend) and `frontend/.env.example` -> `frontend/.env.local`
(frontend). Defaults match local dev (`http://localhost:3000` / `http://127.0.0.1:8000`);
nothing needs to change to run `npm run dev` locally.

## What's already handled for Render's constraints

- **Memory**: both the Swiss Ephemeris reads (`pyswisseph`) and the timezone lookup
  (`TimezoneFinder(in_memory=False)`) read from disk per call rather than loading
  everything into memory up front; place search opens a fresh read-only SQLite
  connection per request instead of holding the dataset in process memory. Peak RSS is
  logged once at startup (`Startup peak memory: NN.N MB`, via `resource.getrusage` -
  visible in the Render service's Logs tab; this call is POSIX-only, so it silently
  no-ops on Windows during local dev).
- **No runtime writes**: the place-search database is opened `mode=ro` (SQLite URI),
  so the process cannot write to it even by accident; nothing else in the request path
  touches the filesystem.
- **Ephemeris size**: only the `_18` Swiss Ephemeris file set is bundled
  (`sepl_18.se1`, `semo_18.se1`, `seas_18.se1`, ~2.4 MB total) - Astrodienst ships these
  in ~600-year blocks, and `_18` is the smallest block that covers the required
  1800-2100 range (it actually extends to 2399; there is no smaller official file that
  covers 1800-2100 alone).

---

# Phase 5: accounts, database and production

Phases 1-4 need none of this - the app runs fully without a database or any account
system. Everything below is only for running the optional sign-in, saved profiles and
the self-hosted path.

## Required environment variables once accounts are enabled

| Variable | Why | If unset |
|---|---|---|
| `ENCRYPTION_KEY` | Field-level encryption of saved birth data | In development, falls back to a derived key and `/api/runtime/stats` reports `encryption_key_from_environment: false`. **With `ENVIRONMENT=production` the API refuses to start**, because that derived key is a constant in public source and anyone could reproduce it. |
| `NEXT_PUBLIC_SOURCE_URL` | The AGPL section 13 source offer: the public repository for the version you are running, shown as "Source code" in the footer | The footer link falls back to `/about`, which states plainly that the URL is unset and that the operator must publish the source. **Serving this to other people without it is a licence violation.** |
| `DATABASE_URL` | Where accounts/profiles live | SQLite at `backend/data/accounts.db` |
| `APP_BASE_URL` | Where magic-link sign-in links point | `http://localhost:3000` |
| `SMTP_HOST` (+ `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`) | Sends sign-in links | Links are **logged, not emailed**, and returned in the API response in development only |
| `ENVIRONMENT` | Set to `production` to stop development conveniences | `development` |
| `SENTRY_DSN` | Optional error monitoring | Nothing is sent anywhere |

Generate the encryption key once and store it somewhere you will not lose it:

```powershell
python -m backend.scripts.generate_key
```

**Rotating `ENCRYPTION_KEY` makes existing saved profiles unreadable.** Decryption fails
loudly rather than returning wrong data. To rotate, export profiles first, rotate, then
re-import.

## Self-hosted path (VPS + Docker Compose)

`docker-compose.yml` runs the API, PostgreSQL and a nightly backup sidecar.

```powershell
copy .env.example .env     # then fill in POSTGRES_PASSWORD and ENCRYPTION_KEY
docker compose up -d --build
docker compose logs -f api
```

- The API image runs as a non-root user and never writes to disk at runtime.
- Backups: a `pg_dump` runs daily into `./backups`, keeping 14 days.
  Restore with `docker compose exec -T db psql -U jyotish jyotish < backups/<file>.sql`.
  **Test a restore before you rely on it** - an untested backup is not a backup.
- Schema: tables are created on first use. There is no migration tool yet; if you change
  a model after going live you will need to add one (Alembic) or migrate by hand.

## Render + Vercel path with accounts

Render's free plan has no persistent disk, so SQLite will not survive a restart. Add a
Render PostgreSQL instance and set `DATABASE_URL` to its internal connection string,
plus `ENCRYPTION_KEY`, `APP_BASE_URL` and the SMTP variables on the service.

## Rate limiting and caching

Both are in-process (`backend/api/runtime.py`): 60 requests/minute per client by
default (`RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS`) and an LRU of 256 computed
charts (`CHART_CACHE_SIZE`). `/health` and `/docs` are exempt so uptime checks never
trip the limiter.

**They are per-process.** Run two workers and you effectively have two caches and double
the rate limit. For more than one instance, move both to Redis before scaling out.

## Measured performance

Chart computation including all Phase 2 rule evaluation:

| Path | Median | p95 |
|---|---|---|
| Cold chart, main thread | 10.4 ms | 13.5 ms |
| Cold chart, worker thread (how FastAPI actually runs sync endpoints) | 23.4 ms | 27.0 ms |
| Cache hit | 0.02 ms | - |

End-to-end over HTTP, including JSON serialisation of the ~99 KB response:

| Endpoint | Median | p95 |
|---|---|---|
| `POST /api/chart`, 30 unique charts | 16.8 ms | 35.5 ms |
| `POST /api/chart`, cached | 9.5 ms | 26.9 ms |
| `POST /api/kp/chart` | 4.9 ms | - |
| `POST /api/forecast/daily` | 17.3 ms | - |
| `POST /api/match`, `/api/numerology` | < 5 ms | - |
| `POST /api/ask` | 1.6 s | - |
| `POST /api/forecast/monthly` (12 months) | 2.0 s | - |

Comfortably inside the 300 ms target for the chart itself. Note the ~2-10x worker-thread
penalty on pyswisseph (see `docs/METHODS.md`) - always measure in the server context, not
a script.

The two slow endpoints are both dominated by the 12-month forecast scan, not by the
chart. `/api/ask` builds a forecast so it can answer questions about timing; it accepts
`include_forecast: false` to skip that when a question is only about the natal chart.

## Memory on a 512 MB instance

| Point | RSS |
|---|---|
| Startup | 84 MB |
| After 30 charts | 93 MB |
| Chart cache full (256 entries) | 134 MB |
| After a further 50 charts plus repeated 24-month forecasts and Ask calls | 136 MB |

The LRU is what bounds this: RSS stops growing once the cache is full, so **136 MB is
the steady state**, about 27 % of Render's free-tier 512 MB. `CHART_CACHE_SIZE` is the
dial if you ever need that lower - each cached chart costs roughly 170 KB of RSS.
(Measured on Windows; Linux RSS is typically a little lower.)

## Accessibility, SEO and PWA

- `axe-core` reports **zero WCAG 2.1 A/AA violations** across the landing form, chart
  results, Planets, KP and Privacy views, including during loading states.
- A translated skip link is the first keyboard stop; focus rings are explicit;
  `prefers-reduced-motion` is honoured.
- `app/layout.tsx` carries Open Graph/Twitter metadata, `app/sitemap.ts` generates
  `/sitemap.xml`, and `public/robots.txt` allows indexing. Set `NEXT_PUBLIC_SITE_URL`
  so canonical URLs are right.
- PWA: `public/manifest.webmanifest` plus an SVG icon makes the app installable. There
  is deliberately **no service worker** - caching stale chart data offline would be
  worse than being honest that the app needs the API.

## Privacy posture

- No third-party analytics, ad SDKs or social pixels. A test
  (`test_principles_audit.py`) fails the build if one is added.
- Error reports are scrubbed of birth data, emails and tokens before sending
  (`backend/api/monitoring.py`), and monitoring is off entirely without a DSN.
- Sign-in links and session tokens are stored only as SHA-256 hashes.

## Deploy order

**Backend first, frontend second.**

An additive backend change is safe for whatever frontend is live - the old page ignores
fields it does not know about. The reverse is not true: a frontend that reads a field
the API has not shipped yet gets `undefined`, and an unguarded read of it white-screens
the page.

So:

1. Push backend changes and wait for Render to report `live`.
2. Then let the frontend deploy.

Both auto-deploy from `main`, so in practice this means: if a change spans both halves,
make the backend change additive and ship it in its own commit first. See the API
contract rules in `docs/METHODS.md`.

Removing or renaming a field is never a single deploy - add the new name, move the
frontend, then remove the old one in a later release.
