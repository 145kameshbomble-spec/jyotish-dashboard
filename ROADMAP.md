# Jyotish Dashboard — Build Roadmap (Phase-wise Claude Code prompts)

A customer-first, non-commercial Vedic astrology web dashboard: exact calculations,
classical-text-based readings that show their reasoning, honest remedies, month-wise guidance.

---

## How to use this file

1. Create an empty project folder, e.g. `D:\Projects\jyotish-dashboard`.
2. Save this file in it as `ROADMAP.md`.
3. Open Claude Code in that folder and paste the **Phase prompt** (or simply say:
   `Read ROADMAP.md and complete Phase 1 only. Stop at the end of the phase and show me test results.`).
4. Do ONE phase at a time. Only start the next phase after every item in that phase's
   **"Done when"** checklist is true.
5. Commit to git at the end of every phase (`git commit -m "Phase 1 complete"`).

Tip: if a phase is big, Claude Code may stop midway. Just say `continue Phase N`.

---

## Product principles (apply to EVERY phase)

Claude Code: copy this section into `PRINCIPLES.md` in Phase 1 and follow it always.

- **Accuracy first.** Calculations must match Jagannatha Hora to within 1 arc-minute.
- **Show the working.** Every reading and remedy shows *why* (the chart facts) and its classical source.
- **Never invent sources.** If a rule's source verse is not known, mark it `source_status: "needs_review"`.
  Never make up chapter/verse numbers.
- **Customer-first, non-commercial.** No shop, no upsells, no paid consultations, no ads, no dark patterns.
- **No fear language.** Difficult periods are described calmly, with guidance on what to focus on.
- **Free remedies first.** Paid items (gemstones, pujas) are optional, never the only option.
- **Gemstones only to strengthen a functional benefic.** Never for a functional malefic.
- **Doshas are always checked with their cancellation rules** before being shown.
- **Health / legal / money topics** show a note to consult a qualified professional.
- **Privacy.** Birth data encrypted at rest, never sold or shared, one-click delete of all data.
- **License.** AGPL-3.0 (compatible with the Swiss Ephemeris AGPL option).
- **Bilingual.** English + Hindi; all UI text goes through i18n from day one.

---

## Tech stack (fixed)

| Layer | Choice |
|---|---|
| Astronomy | `pyswisseph` with full Swiss Ephemeris `.se1` files (not Moshier) |
| Backend | Python 3.11+, FastAPI, pydantic, pytest |
| Places/timezones | GeoNames `cities15000` + `timezonefinder` + `zoneinfo` (historical offsets) |
| Database | SQLite in development → PostgreSQL in production |
| Frontend | Next.js (App Router) + TypeScript + Tailwind, SVG chart components |
| i18n | `next-intl` (frontend), JSON string files (backend texts) |
| Reports | WeasyPrint or Playwright PDF (Phase 4) |

Folder layout:
```
jyotish-dashboard/
  backend/
    engine/        # pure calculation functions
    rules/         # rule base (JSON) + rule evaluator
    remedies/      # remedy catalogue + remedy engine
    forecast/      # transits, monthly scoring
    api/           # FastAPI routes
    data/          # ephemeris files, GeoNames
    tests/
  frontend/
  docs/            # PRINCIPLES.md, METHODS.md, LICENSE_NOTES.md
  ROADMAP.md
```

---

# PHASE 1 — Calculation engine + basic kundli dashboard

**Goal:** an exact, tested kundli. Everything later depends on this.

### Prompt to paste

```
Read ROADMAP.md. Build PHASE 1 only. Follow the "Product principles" and "Tech stack" sections exactly.

SETUP
- Create the folder layout from ROADMAP.md, git init, .gitignore, README, .env.example,
  one command to run backend + frontend together.
- Create docs/PRINCIPLES.md (copy from ROADMAP.md), docs/LICENSE_NOTES.md
  (Swiss Ephemeris dual license; we use AGPL-3.0), LICENSE (AGPL-3.0).
- Download Swiss Ephemeris data files (sepl_18.se1, semo_18.se1, seas_18.se1 and the
  ranges needed for 1800-2100) into backend/data/ephe and point pyswisseph at them.

INPUT
- Name, date of birth, time of birth, "time uncertain by ± N minutes" option, place.
- Place autocomplete from GeoNames cities15000 (download once into backend/data).
- Resolve the HISTORICAL UTC offset for that date and place with zoneinfo
  (must handle India before 1955, war time, and DST abroad). Show the offset used.
- Settings: ayanamsa (Lahiri default; Raman, KP, True Chitrapaksha), node type
  (mean/true, default mean), chart style (North/South Indian), language (en/hi).

ENGINE (backend/engine, pure functions, typed, unit-tested)
1. Sidereal longitudes, latitude, speed, retrograde for Sun..Saturn, Rahu, Ketu.
2. Lagna; whole-sign houses for rashi; Sripati / Bhava Chalit cusps.
3. Per planet: sign, degree, nakshatra, pada, nakshatra lord, house, dignity
   (exalted / debilitated / moolatrikona / own / great friend / friend / neutral / enemy /
   great enemy using natural + temporary friendship per BPHS), combustion (BPHS orbs,
   including retrograde orbs for Mercury and Venus), planetary war.
4. Divisional charts per Parashari rules: D1 D2 D3 D4 D7 D9 D10 D12 D16 D20 D24 D27 D30 D40 D45 D60.
5. Vimshottari dasha: Maha, Antar, Pratyantar with exact start/end datetimes from the
   Moon's nakshatra balance (year length configurable, default 365.25 days).
6. Birth panchang: tithi, vara (sunrise-based), nakshatra, yoga, karana; sunrise/sunset.
7. Functional nature of each planet for the lagna: functional benefic / malefic /
   yogakaraka / maraka / badhaka (Parashari rules).
8. Shadbala (all six components, in rupas, with required minimums) and
   Ashtakavarga (all 7 BAVs + SAV).
9. planet_status object per planet: role, strength score, dignity, afflictions
   (malefic conjunction/aspect, combustion, debilitation, war), active_now
   (is it current maha/antar lord).
10. Birth-time sensitivity: minutes earlier/later until Lagna, D9 Lagna, D10 Lagna,
    Moon nakshatra, and current dasha would change. Return as warnings.

API
- POST /api/chart -> full JSON of everything above (versioned schema).
- GET /api/places?q= -> place search.
- OpenAPI docs on.

FRONTEND
- Clean, modern, mobile-first. No clutter, no ads, no popups.
- Birth form with place autocomplete and timezone confirmation.
- Results with tabs: Overview (lagna, rashi, nakshatra, current dasha, sensitivity warning),
  Charts (D1, Chandra, D9, selector for all vargas, North/South toggle), Planets table,
  Strength (Shadbala bar chart, Ashtakavarga grid), Dasha (expandable timeline,
  current period highlighted), Panchang.
- All strings through next-intl; English complete, Hindi keys created.

VALIDATION (most important)
- backend/tests/reference_charts.json with 15 charts across eras and places, including:
  pre-1955 India, a southern-hemisphere birth, a DST birth abroad, a birth near midnight,
  and a lagna near a sign boundary.
- Fields for expected values from Jagannatha Hora left as TODO for me to fill in;
  tests skip (not fail) while TODO.
- Assertions: longitudes within 1 arc-minute; correct sign, nakshatra, pada, every varga
  placement; dasha start dates within 1 day; Shadbala within 2%.
- Also cross-check internal consistency (e.g. Ketu = Rahu + 180°, D1 sign from longitude).

ORDER OF WORK
Engine + tests -> API -> frontend. Run tests and show results before starting the UI.
Write docs/METHODS.md explaining every formula/rule used, with sources.
Stop at the end of Phase 1.
```

### Done when
- [ ] All tests pass, and I have filled in Jagannatha Hora values for at least 10 charts and they match.
- [ ] Pre-1955 Indian chart shows the correct offset.
- [ ] Dashboard shows D1, D9, planets, dasha, panchang, Shadbala, Ashtakavarga.
- [ ] Birth-time sensitivity warning appears for a chart with lagna near a sign edge.

---

# PHASE 2 — Rule engine: yogas, doshas, readings, remedies

**Goal:** readings like a careful jyotishi, each with its reasoning and source, plus honest remedies.

### Prompt to paste

```
Read ROADMAP.md and docs/PRINCIPLES.md. Phase 1 is complete. Build PHASE 2 only.

RULE BASE (backend/rules)
- Schema per rule: id, category (yoga | dosha | house_reading | planet_in_house |
  planet_in_sign | lord_in_house | remedy), conditions (machine-readable JSON DSL),
  cancellations (list of condition sets), strength_modifiers, result_en, result_hi,
  source {text, chapter, verse}, source_status (verified | needs_review),
  confidence (low | medium | high), life_areas (career, wealth, marriage, health,
  children, education, family, spirituality), tags.
- Write a small condition DSL + evaluator (e.g. {"planet":"Jupiter","in_house_from":"Moon",
  "houses":[1,4,7,10]}) with unit tests. No hard-coded if/else per yoga.
- Source texts: if an "Astrology Books" folder exists nearby, use the plain-text/OCR of
  BPHS, Brihat Jataka, Saravali, Phaladeepika as reference. Otherwise write rules from
  well-established standard definitions and mark source_status "needs_review".
  NEVER invent verse numbers.
- Initial content:
  * Yogas (~60): Pancha Mahapurusha, Gajakesari, Raj yogas (kendra-trikona lord
    combinations), Dhana yogas, Viparita Raj yogas, Neecha Bhanga Raj yoga, Budhaditya,
    Chandra-Mangala, Adhi, Sunapha/Anapha/Durudhara, Kemadruma (with cancellations),
    Parivartana yogas, Daridra yogas.
  * Doshas with full cancellation rules: Manglik (all classical exceptions),
    Kaal Sarp (and partial), Pitra, Guru-Chandal, Grahan, Kemadruma.
  * Readings: each planet in each house (108), each house lord in each house (144),
    lagna by sign (12), Moon nakshatra (27).

SYNTHESIS (key to accuracy)
- Do NOT just list rule texts. For each life area, combine: house + its lord + karaka +
  planets in/aspecting + relevant varga (D9 marriage, D10 career, D7 children, D2 wealth,
  D4 property) + Shadbala/Ashtakavarga strength.
- Output per life area: summary (2-4 sentences), strength rating, supporting factors,
  challenging factors, and the list of rule ids used.
- Language rules: calm, non-fatalistic, no fear words (add a banned-words test over all
  result texts, e.g. "death", "disaster", "ruin", "curse", "guaranteed").

REMEDY ENGINE (backend/remedies)
- Per planet decide action: STRENGTHEN (functional benefic AND weak) / PACIFY
  (functional malefic or afflicted AND active in current dasha/antar or difficult transit)
  / NONE.
- Remedy catalogue per planet, tiered:
  1 free_behavioural (conduct, seva), 2 free_mantra (mantra text in Devanagari +
  transliteration + meaning, count, day, time), 3 low_cost (daan items + day, fasting,
  temple/deity), 4 optional_gemstone (ONLY when action == STRENGTHEN; include caution
  text and "consult before buying").
- Dosha remedies only if the dosha is present AFTER cancellations.
- Each remedy card: remedy, reason (generated from chart facts), source, duration
  (tied to dasha/transit end date), difficulty, tier.
- Tests: never a gemstone for a functional malefic; free tiers always present;
  no remedy for a cancelled dosha.

UI
- "Life areas" page: one card per area with summary, strength bar, and a
  "Why?" panel listing the chart facts + rule sources.
- "Yogas & Doshas" page: present / cancelled (with the cancelling reason) / absent.
- "Remedies" page: grouped by planet and by tier, free first, with a personal
  checklist (stored locally) to track daily practice.
- "How we work" page explaining methods, sources and limitations honestly.
- docs/RULES.md listing every rule and its source_status.

Stop at the end of Phase 2 and show me: test results, rule count by source_status,
and the full JSON output for one reference chart.
```

### Done when
- [ ] Rule DSL + evaluator tested; ~60 yogas, doshas with cancellations, house readings loaded.
- [ ] Life-area cards show "Why?" with sources.
- [ ] Remedy tests pass (no gemstone for malefics, free remedies always first).
- [ ] I've reviewed `RULES.md` and the "needs_review" list.

---

# PHASE 3 — Forecasting: month-wise and daily

**Goal:** "What does this month / this year hold for me", timed the way jyotishis time events.

### Prompt to paste

```
Read ROADMAP.md and docs/PRINCIPLES.md. Phases 1-2 are complete. Build PHASE 3 only.

TRANSITS (backend/forecast)
- Daily sidereal positions for any date range; sign ingress dates, retrograde/direct
  stations, nakshatra changes for slow planets.
- Gochar from Moon and from Lagna for every planet, including Vedha (obstruction) rules
  for transits from the Moon.
- Ashtakavarga transit strength: bindus of the transiting planet's BAV in the sign it
  transits, and SAV of that sign.
- Sade Sati (three phases) and Dhaiya/Kantaka Shani: exact start/end dates over the
  whole life, plus the current status.
- Jupiter and Saturn double-transit on houses (classical event-timing technique).

MONTHLY SCORING ENGINE
- For each month of the next 24 months and each life area, compute a score from:
  1 natal promise (Phase 2 life-area strength) - you cannot get what the chart doesn't promise,
  2 dasha/antar/pratyantar lords' relation to the area's houses and karakas,
  3 transits (gochar + Ashtakavarga bindus + double transit),
  4 Sade Sati / Dhaiya influence.
- Make weights configurable in one file; document the method in docs/METHODS.md.
- Output per month per area: score (-2..+2), label (supportive / mixed / challenging /
  neutral), top 3 reasons, and key dates (ingresses, stations, dasha changes).
- Only state a strong prediction when at least two of {natal promise, dasha, transit}
  agree; otherwise use softer wording. Test this rule.

DAILY
- Daily panchang for the user's current location: tithi, nakshatra, yoga, karana, vara,
  sunrise/sunset, Rahu Kaal, Yamaganda, Gulika, Abhijit muhurta.
- Tara Bala and Chandra Bala for the user (good/neutral/avoid day indicator).

UI
- "Year ahead" timeline: a 12/24-month heatmap (rows = life areas, columns = months),
  click a cell for reasons, key dates and relevant remedies from Phase 2.
- "This month" page: plain-language summary, what to focus on, what to be careful
  about, key dates, linked remedies.
- "Today" widget: panchang + personal day quality.
- "Sade Sati" page: lifetime timeline with current phase.

Stop at the end of Phase 3. Show me the 12-month output for two reference charts.
```

### Done when
- [ ] Ingress/station dates match a published panchang/ephemeris for 2027.
- [ ] Sade Sati dates match Jagannatha Hora for 3 test charts.
- [ ] Heatmap + monthly page working with reasons.

---

# PHASE 4 — Birth-time rectification, matching, reports, Hindi, numerology

### Prompt to paste

```
Read ROADMAP.md and docs/PRINCIPLES.md. Phases 1-3 are complete. Build PHASE 4 only.

BIRTH-TIME RECTIFICATION
- Guided flow: user enters a time window (e.g. 10:00-11:00) and 5-10 major life events
  with dates (marriage, first job, childbirth, parent's death, relocation, major illness).
- For candidate times at 1-minute steps across the window: compute lagna, D9 and D10
  lagna, and dasha periods; score how well each event matches the dasha/antar lords and
  transits relevant to that event's houses.
- Show the top 3 candidate times with confidence and explanation; never auto-overwrite
  the user's time - let them choose.
- Also show which readings change between candidate times.

KUNDLI MILAN
- Ashtakoota (36 gunas): Varna, Vashya, Tara, Yoni, Graha Maitri, Gana, Bhakoot, Nadi,
  with classical exceptions (e.g. Nadi and Bhakoot dosha cancellations).
- Manglik comparison for both charts WITH all cancellations.
- Beyond gunas: compare 7th house, 7th lord, Venus/Jupiter, D9 of both, and current dashas.
- Calm wording: present compatibility areas and what to work on; never say "do not marry".

PDF REPORT
- Downloadable report (English/Hindi): charts, planets, dashas, life areas with reasons,
  yogas/doshas, 12-month forecast, remedies. Clean typography, no branding upsell.

HINDI
- Complete Hindi translation of UI and all rule/remedy texts (Devanagari). Review terms
  for correct jyotish vocabulary. Language toggle everywhere.

NUMEROLOGY (optional module)
- Chaldean system per Cheiro's Book of Numbers: name number, birth number, destiny
  number, meanings for 1-52. Clearly labelled as a separate system.

Stop at the end of Phase 4.
```

### Done when
- [ ] Rectification returns sensible candidates for a chart with known events.
- [ ] Guna matching matches a standard calculator for 5 test couples.
- [ ] PDF downloads correctly in both languages.

---

# PHASE 5 — Accounts, privacy, "Ask your chart" AI, KP mode, launch

### Prompt to paste

```
Read ROADMAP.md and docs/PRINCIPLES.md. Phases 1-4 are complete. Build PHASE 5 only.

ACCOUNTS & PRIVACY
- Optional sign-in (email magic link or Google). App fully usable without an account
  (charts kept in the browser).
- Saved family profiles. Birth data encrypted at rest (field-level encryption).
- One-click "delete everything". Data export (JSON). Clear privacy page.
- No third-party trackers or ad SDKs. Privacy-friendly analytics only (e.g. self-hosted).

ASK YOUR CHART (AI)
- A chat that answers ONLY from the computed chart JSON, rule results, and forecast data
  (retrieval over these, not general knowledge).
- Every answer cites which chart facts and rules it used; if the data doesn't support an
  answer, it says so.
- Follows all principles: no fear language, no fatalism, refers health/legal/money
  decisions to professionals, never pushes paid remedies.
- Add an evaluation set of 50 questions with expected behaviour and test it.

KP MODE
- KP ayanamsa, Placidus cusps, star lord / sub lord / sub-sub lord for cusps and planets,
  significators (4 levels), ruling planets. Separate tab; Parashari stays default.

PRODUCTION
- PostgreSQL, Docker compose, environment configs, rate limiting, caching of chart
  calculations, error monitoring, automated backups.
- Performance: chart computation < 300 ms; page load < 2 s on mobile.
- Accessibility (WCAG AA), SEO for public pages, PWA (installable on phones).
- Deployment guide (e.g. a VPS or Render/Railway + Vercel).

PRE-LAUNCH QUALITY
- Export 30 anonymised sample outputs for review by 2-3 experienced jyotishis;
  create docs/REVIEW_LOG.md to record disagreements and the rule changes made.
- Final audit against docs/PRINCIPLES.md (fear words, upsells, gemstone rule, privacy).

Stop at the end of Phase 5 with a launch checklist.
```

### Done when
- [ ] Expert review done and rules updated.
- [ ] Privacy, delete, export all working.
- [ ] AI chat passes the evaluation set.
- [ ] Deployed publicly.

---

## Your manual tasks along the way

| When | Task |
|---|---|
| Phase 1 | Install **Jagannatha Hora** (free) and fill expected values for 10+ test charts |
| Phase 2 | Read `RULES.md`; check "needs_review" rules against the books |
| Phase 3 | Compare 2027 ingress dates with a printed panchang |
| Phase 4 | Test rectification with your own and family members' life events |
| Phase 5 | Find 2-3 experienced jyotishis to review outputs before launch |
