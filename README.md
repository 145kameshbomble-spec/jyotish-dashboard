# Jyotish Dashboard

A customer-first, bilingual Vedic astrology dashboard using the Swiss Ephemeris.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
npm install
npm --prefix frontend install
```

## Run (backend + frontend together)

```powershell
npm run dev
```

This runs `uvicorn` (http://127.0.0.1:8000, docs at `/docs`) and `next dev`
(http://localhost:3000) together. Use `npm run dev:backend` / `npm run dev:frontend`
to run either one alone.

## Tests

```powershell
npm test
```

(equivalent to `python -m pytest backend/tests -q`). Frontend type-check:
`npx tsc --noEmit` from `frontend/`.

## Principles and methods

See `docs/PRINCIPLES.md`, `docs/METHODS.md`, and `docs/RULES.md`.

## Deployment

Backend on Render (free plan, via `render.yaml`), frontend on Vercel. See
`docs/DEPLOY.md` for the full step-by-step. Config is entirely environment-variable
driven - see `.env.example` (backend) and `frontend/.env.example` (frontend).
