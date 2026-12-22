# Launch Checklist

What is done, what you must do before launching, and what is honestly still open.

Items marked **[auto]** are enforced by the test suite - they fail the build if they
regress. Items marked **[you]** need a human and cannot be automated.

---

## 1. Blockers - do not launch until these are done

| # | Item | Why it blocks | Status |
|---|---|---|---|
| B1 | **[you]** Fill Jagannatha Hora reference values in `backend/tests/reference_charts.json` | The accuracy test currently **skips**. "Accuracy first" is the top principle and it is unverified against an independent implementation. 15 charts are waiting, including pre-1955 India, southern hemisphere, DST abroad, near-midnight and a sign-boundary lagna. | ⬜ Open |
| B2 | **[you]** Expert review round (2-3 jyotishis) | Every one of the 64 yoga/dosha rules is `needs_review`. Generate samples with `python -m backend.scripts.export_review_samples review_samples 30`, then record outcomes in `docs/REVIEW_LOG.md`. | ⬜ Open |
| B3 | **[you]** Set `ENCRYPTION_KEY` from `python -m backend.scripts.generate_key` | Without it the app silently uses a *derived development key*. Saved birth data would be encrypted with a key anyone can reproduce from the source. Verify via `/api/runtime/stats` → `encryption_key_from_environment: true`. | ⬜ Open |
| B4 | ~~Set `ALLOWED_ORIGINS`~~ | Set to `https://jyotish-dashboard-lime.vercel.app` on the Render service. | ✅ Done |
| B5 | **[you]** Configure SMTP, or ship without sign-in | With no `SMTP_HOST`, magic links are **logged, not emailed** - nobody can actually sign in. That is the chosen default for the first deploy (see `render.yaml`): Render's free plan has no persistent disk, so SQLite profiles would be wiped on every restart and idle spin-down. No sign-in means no data to lose, and every feature works signed out. Enable accounts only alongside a real database. | 🟡 Deliberately off for first deploy |
| B6 | **[you]** Set `ENVIRONMENT=production` | Otherwise the magic-link API response still includes `development_link`, which hands out a working sign-in link over the API. | ⬜ Open |
| B7 | **[you]** Take a backup **and restore it once** | `docker-compose.yml` dumps nightly to `./backups`, but an untested restore is not a backup. | ⬜ Open |
| B8 | **[you]** Shadbala calibration decision | The six components are placeholders whose absolute scale does not match the classical required-minimum rupas; life-area strength is therefore ranked *relatively* within a chart. Either recalibrate against Jagannatha Hora or keep the relative approach and state it in the UI. Currently stated only in `docs/METHODS.md`. | ⬜ Open |
| B9 | ~~AGPL source offer~~ | Source published at **https://github.com/145kameshbomble-spec/jyotish-dashboard** and set as `NEXT_PUBLIC_SOURCE_URL` on the Vercel project, so the footer link on every page resolves. | ✅ Done |
| B10 | **[you]** Name the operator on `/privacy` | The policy tells users to contact "whoever operates this instance" and warns them to treat an unnamed instance as unofficial. Put a real contact there before inviting anyone to create an account. | ⬜ Open |

---

## 2. Done and enforced

### Principles (`backend/tests/test_principles_audit.py`)
- ✅ **[auto]** No fear language anywhere user-facing - rules, readings, life areas, remedies, forecast reasons, Ask answers **and the UI copy itself, in both languages**. The Hindi scanner knows that `नाश` inside `कल्पनाशील` is not a fear word, that `पाप ग्रह` is simply the term for a malefic, and that `दुर्भाग्य` under negation is the calm framing the principle asks for.
- ✅ **[auto]** Gemstones only ever offered to *strengthen a functional benefic*, never to pacify a malefic.
- ✅ **[auto]** Free remedies first; a gemstone tier is always labelled optional and says to consult someone.
- ✅ **[auto]** Every dosha defines cancellations and carries separate cancelled text.
- ✅ **[auto]** No rule cites a chapter or verse it has not verified - unverified rules keep `chapter`/`verse` as `null`.
- ✅ **[auto]** Numerology compound-number meanings left empty rather than invented (0 of 43 filled, reported by the API).
- ✅ **[auto]** Health/legal/money topics refer to a qualified professional - in life areas, the report, and Ask.
- ✅ **[auto]** No upsell language anywhere.
- ✅ **[auto]** No third-party trackers, ad SDKs or analytics dependencies.
- ✅ **[auto]** Birth fields on saved profiles exist only in encrypted columns.
- ✅ **[auto]** Licence is AGPL-3.0.
- ✅ **[auto]** English and Hindi UI key sets are identical; every API `_en` string has a non-empty `_hi`.

### Privacy and security
- ✅ **[auto]** Production **refuses to start** without `ENCRYPTION_KEY`, instead of silently encrypting birth data with the development key that is a constant in public source.
- ✅ No secrets in the repository; `.env` has never been committed and is ignored; both `.env.example` files hold placeholders only.
- ✅ App fully usable signed out; charts stay in the browser.
- ✅ Field-level encryption verified by reading the raw database file.
- ✅ Sign-in links and session tokens stored only as hashes; links expire in 15 min, single use.
- ✅ One-click delete cascades to profiles and sessions; JSON export returns everything.
- ✅ Error reports scrubbed of birth data, emails and tokens; monitoring off without a DSN.
- ✅ Privacy page in both languages, reachable without an account.

### Ask Your Chart
- ✅ Answers only from computed chart facts; every answered reply contains the verbatim text of each cited fact.
- ✅ Refuses longevity, medical and legal/financial decisions; redirects to professionals.
- ✅ Says so honestly when the data does not support an answer.
- ✅ 50-question evaluation set passing.

### Licence and legal pages
- ✅ **[auto]** AGPL source offer in the footer of every page, including the dashboard.
- ✅ **[auto]** `/about` states AGPL-3.0 and that the Swiss Ephemeris (Astrodienst) is used under its AGPL option, which is why this project is AGPL.
- ✅ **[auto]** `/terms` says astrology is guidance not certainty, and points health → doctor, legal → lawyer, money → financial professional.
- ✅ **[auto]** `/privacy` covers what is stored, what never is, browser storage, retention, processors, export and deletion.
- ✅ **[auto]** No upsell language in any of the new legal copy; all of it exists in English and Hindi.

### Quality and performance
- ✅ **181 backend tests pass**, 1 skipped (B1). `npm test`
- ✅ **62 end-to-end browser checks pass** across two drivers, zero console errors. `npm run test:e2e` (needs both servers up; a failed check exits non-zero).
- ✅ Chart computation 23 ms median / 27 ms p95 on a worker thread, against a 300 ms target. Cache hits 0.02 ms.
- ✅ Over HTTP: `POST /api/chart` 17 ms median, 36 ms p95, 99 KB response.
- ✅ Memory plateaus at **136 MB** with the 256-entry chart cache full — 27 % of Render's 512 MB, and flat under continued load.
- ✅ **Zero WCAG 2.1 A/AA violations** (axe-core) across landing, chart results, Planets, KP and Privacy, including loading states.
- ✅ Translated skip link is the first keyboard stop; explicit focus rings; `prefers-reduced-motion` honoured.
- ✅ SEO metadata, Open Graph, `robots.txt`, `/sitemap.xml`; PWA manifest and icon.
- ✅ Rate limiting (60/min/client) and chart caching, with `/health` exempt.
- ✅ Docker + PostgreSQL + nightly backup compose file; API runs as non-root.

---

## 3. Known limitations - decide whether to state these in the UI

These are real and documented. None is a bug; each is a place where the app is less
certain than it may appear.

| Area | Limitation |
|---|---|
| Shadbala | Placeholder component formulas; absolute scale not classically calibrated (B8). |
| Ashtakoota | **Vashya and Yoni** use a declared simplification where the full classical matrix is not reproduced; both are badged `simplified` in the UI. |
| Vedha (transits) | Obstruction pairs vary considerably between texts; flagged as the **priority** item for expert review. |
| Pratyantardasha | Not implemented - the monthly forecast uses maha + antar only. |
| Numerology | Compound-number readings (10-52) not transcribed. |
| Rule sourcing | All 64 rules `needs_review`; readings are template-generated from lookup tables. |
| Google sign-in | Not implemented. Magic link only (the roadmap allowed either). |
| Service worker | Deliberately none - stale cached chart data would be worse than requiring the API. |
| Schema migrations | Tables are created on first use; no Alembic. Adding a column after launch needs manual work. |
| Scaling | Cache and rate limiter are per-process. Move to Redis before running >1 instance. |

---

## Deployed

| Piece | URL |
|---|---|
| Source | https://github.com/145kameshbomble-spec/jyotish-dashboard |
| API (Render, free) | https://jyotish-dashboard-api.onrender.com |
| App (Vercel) | https://jyotish-dashboard-lime.vercel.app |

Accounts are deliberately not enabled - see `render.yaml` for why and what to set if
that changes. The API sleeps after 15 minutes idle on the free plan; the first request
afterwards takes 30-60s and the frontend shows a "waking up" message while it does.

---

## 4. Launch day runbook

1. `npm test` → expect **181 passed, 1 skipped** (0 skipped once B1 is done).
2. `cd frontend && npx tsc --noEmit && npx next build` → clean.
   **Stop the dev server first.** `next dev` and `next build` share `frontend/.next`; building
   while dev is running leaves the dev server serving 404s for its own JS bundles, so the page
   loads but nothing is clickable. Restarting `next dev` fixes it.
3. `npm run test:e2e` against the running pair → expect **62/62 checks**, no console errors.
4. Set every environment variable in `.env.example`; confirm `/api/runtime/stats` shows
   `encryption_key_from_environment: true`. (With `ENVIRONMENT=production` the API will
   not start at all without it.)
5. Deploy per `docs/DEPLOY.md`, then smoke-test on the live URL:
   - the footer "Source code" link resolves to the published repository
   - `/health` returns `{"status":"ok"}`
   - calculate a chart; open Life Areas, Year Ahead, KP, Ask
   - request a magic link and actually receive the email
   - save a profile, export JSON, delete everything
   - switch to हिंदी and re-check the same pages
   - print the Report to PDF and confirm Devanagari renders
6. Confirm backups are being written, and restore one into a scratch database.
7. Watch error monitoring and `/api/runtime/stats` for the first day.

---

## 5. After launch

- Work through `docs/REVIEW_LOG.md` as reviewers respond; promote rules to `verified`
  **only** with a named text and a chapter/verse.
- Revisit B8 (Shadbala) once reference values exist.
- Add Alembic before the first schema change.
- Move cache and rate limiting to Redis if you scale past one instance.
