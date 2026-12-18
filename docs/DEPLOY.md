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
