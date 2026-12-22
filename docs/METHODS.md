# Calculation Methods

This document describes Phase 1 formulas and identifies review status. Where a classical source is not cited inline, the implementation is provisional and needs astrologer review.

## Astronomy
- **Ephemeris:** pyswisseph, Swiss Ephemeris `.se1` files, full precision ephemeris (not Moshier).
- **Julian day:** local birth time is resolved to a timezone-aware UTC datetime, then converted to Universal Time Julian day.
- **Ayanamsa:** Lahiri default; Raman, Krishnamurti/KP and True Chitra are Swiss Ephemeris sidereal modes.
- **Sidereal longitude:** tropical longitude minus selected ayanamsa.
- **Nodes:** mean node default; true node optional. Ketu is Rahu + 180 degrees.

## Lagna and Houses
- Lagna uses the selected geographic latitude/longitude and Swiss Ephemeris house calculation.
- Rashi/whole-sign houses use signs counted from the Lagna sign.
- Sripati/Bhava-Chalit cusps are represented as sign-based and degree-based cusp data for UI and future house analysis.
- Source status: needs_review until compared with Jagannatha Hora.

## Nakshatra and Divisional Charts
- Nakshatra length is 360/27 degrees; each pada is one quarter.
- Divisional charts D1 through D60 use Parashari sign transformation rules implemented in `backend/engine/core.py`.
- Source status: needs_review where Jagannatha Hora reference values are not yet supplied.

## Vimshottari Dasha
- 27 nakshatras are mapped to the nine Vimshottari lords.
- The birth nakshatra balance is `(segment elapsed / segment length) × first-lord duration` and the remaining years start from birth.
- Mahadasha durations use 7/20/6/10/7/18/16/19/17 years for Ketu through Mercury.
- Antar periods use proportional 120-year Vimshottari distribution. Default year length is 365.25 days and is configurable.
- Source status: needs_review for exact dates until JHora comparisons are filled.

## Panchang
- Tithi = Moon longitude minus Sun longitude divided by 12 degrees.
- Vara is sunrise-based: a birth before local sunrise uses the previous civil day.
- Nakshatra = Moon longitude / 360 × 27.
- Yoga = (Sun longitude + Moon longitude) / 360 × 27, mapped cyclically.
- Karana = half-tithi sequence.
- Sunrise/sunset use Swiss Ephemeris geographic rise/set routines.
- **Fixed during Phase 3, two related bugs**: (1) sunrise was found via
  `swe.rise_trans` searching *forward* from the exact birth/reference moment - for any
  birth after that day's actual local sunrise (the common case), this silently returned
  the *following* day's sunrise instead, and sunset was a flat `sunrise + 12h`
  approximation. Fixed by searching forward from that civil day's local midnight
  (`sunrise_sunset_for_local_date`, using the already-resolved IANA zone) and then
  finding the next sunset after the correct sunrise - both the birth chart's `panchang`
  and the Phase 3 daily report now get the right calendar day's real sunrise/sunset.
  (2) The sunrise-based `vara` shift then subtracted a day from the UTC *moment*
  rather than the local *calendar date*, which silently broke whenever the two differ
  (e.g. a 1am IST birth is already the previous day in UTC) - a day's extra, wrong
  shift. Both are covered by
  `test_vara_is_stable_across_birth_time_of_day_and_shifts_only_at_sunrise`.

## Strength and Ashtakavarga
- Shadbala components are represented as sthana, dig, kala, chesta, naisargika and drik values.
- Components are summed and converted to rupas by division by 60.
- Required minimum rupas are traditional Parashari working defaults and should be reviewed against the chosen source edition.
- **Fixed during Phase 3**: Ashtakavarga (`backend/engine/strength.py`) now implements the
  full classical 8-contributor Bhinnashtakavarga (each of the 7 grahas' BAV is built from
  houses counted from all 7 grahas *and* the lagna, not just the planet's own position),
  producing the real 0-8-per-contributor / 0-56-per-sign SAV scale. The table is
  self-checked at import time against the well-known total-bindu benchmarks (Sun 48,
  Moon 49, Mars 39, Mercury 54, Jupiter 56, Venus 52, Saturn 39). The previous
  single-contributor version produced only a 0-7 scale, which silently made the Phase 2
  life-area SAV signal (calibrated to the correct 28-strong/20-weak classical
  benchmarks) always read as weak - this is now fixed as a side effect of the proper
  implementation, with no change needed to the Phase 2 thresholds themselves.
  `source_status` stays `needs_review` (no specific verse cited) but confidence is
  higher now that all seven per-planet checksums match the standard reference totals.
- **Fixed during Phase 3**: `sidereal_longitudes` (`backend/engine/core.py`) was reading
  `swe.calc_ut()`'s index [1] (ecliptic latitude) as "speed" and never passed
  `FLG_SPEED`, so the `retrograde` flag was actually tracking latitude's sign, not
  motion - meaningless for Sun/Moon (whose latitude hovers near zero) and wrong for
  every other planet too. Fixed to read index [3] (speed in longitude) with
  `FLG_SPEED` set. This affects the `retrograde` flag shown on the Planets tab, the
  Mercury/Venus retrograde combustion-orb widening, and is required for Phase 3's
  station detection. A regression test (`test_sun_and_moon_are_never_retrograde`)
  guards against this recurring.

## Timezone and Place
- Historical offsets use IANA `zoneinfo`, including pre-1955 India, war time and DST rules.
- Place search uses a compact SQLite database (`backend/data/places.sqlite3`, ~2.6 MB)
  built from GeoNames `cities15000.txt` by `backend/scripts/build_places_db.py`. Only
  name, country, admin1, lat, lon, timezone, and population are kept; the raw ~8.6 MB
  GeoNames dump (with its alternate-name columns) is not committed - see `docs/DEPLOY.md`.

## Birth-Time Sensitivity
- The engine recalculates Lagna, D9/D10 Lagna and Moon nakshatra at configurable minutes before/after birth.
- Results are warnings, not automated birth-time changes.

## Phase 2: Rule Engine, Readings, Life Areas, Remedies
- **Condition DSL** (`backend/rules/dsl.py`): yogas and doshas are declared as JSON condition
  trees (`backend/rules/data_yogas.json` - 57 yogas, `data_doshas.json` - 7 doshas),
  evaluated against a `facts` dict built from the chart (`backend/rules/facts.py`) - not
  hard-coded per-yoga Python. Graha drishti (full aspects) is computed there: every
  planet aspects its 7th house, with Mars/Jupiter/Saturn casting additional full aspects
  (4th/8th, 5th/9th, 3rd/10th). Three primitives (`lagna_lord_dignity`,
  `lagna_lord_in_house`, `aspect_on_lagna_lord`) resolve the lagna lord dynamically per
  chart, for yogas like Chamara that depend on whichever planet that happens to be.
- Every rule - yoga or dosha - carries `cancellations` (a list of condition sets; if any
  matches, status becomes `"cancelled"` and a separate, honest cancelled-text is shown
  instead of the affliction/benefit text) and `strength_modifiers` (condition + numeric
  adjustment pairs that shift a *present* rule's `strength_score` away from its default
  1.0 - e.g. Budhaditya Yoga scores lower when Mercury is combust, higher when Mercury is
  also in its own sign). Most rules have no modifiers and simply stay at 1.0. See
  `docs/RULES.md` for every rule, its `source_status`, and how many cancellations/
  modifiers it defines - all rules are currently `needs_review`.
- **Readings** (planet-in-house x9x12, house-lord-in-house x12x12, lagna-by-sign x12,
  Moon-nakshatra x27 - `backend/rules/readings.py`) are generated from small lookup
  tables (house significations, planet keywords, sign/nakshatra traits), not 291
  individually authored sentences, so no single reading claims more precision than
  "general classical signification."
- **Life-area synthesis** (`backend/rules/synthesis.py`) combines each area's house
  lord(s), karaka(s), *other planets occupying or aspecting the house* (classified
  benefic/malefic by functional role), relevant varga placement, Ashtakavarga SAV
  bindus for the house's sign (28+ read as strong, 20 or below as weak - commonly cited
  benchmarks), and any tagged yogas/doshas (weighted by their own `strength_score`, not
  counted flatly) into one summary per area. Shadbala is ranked **relatively** against
  the other six classical grahas in the same chart, rather than against the engine's
  absolute `required_minimum` rupas constants - those constants assume a properly
  calibrated Shadbala total, and the current Shadbala formula is an acknowledged
  placeholder (see above) whose absolute scale does not line up with them yet, which
  would otherwise make every chart read as uniformly "weak" (or, if rescaled,
  uniformly "strong"). Revisit this once Shadbala itself is validated. Each area also
  returns `related_rules` (the full text + source of every matched yoga/dosha) for the
  UI's "Why?" panel, not just bare rule ids.
- **Remedy engine** (`backend/remedies`): per planet, STRENGTHEN only for a functional
  benefic/yogakaraka that ranks relatively weak; PACIFY only for a functional
  malefic/maraka/badhaka that is afflicted or currently active in the dasha/antardasha;
  otherwise no remedy card at all. A gemstone tier is attached only on STRENGTHEN - never
  to pacify a malefic. Free tiers (behavioural conduct, mantra, daan/fasting) are always
  included whenever any remedy is warranted, each card also carries a `source` (general
  graha-shanti tradition, `needs_review`). Dosha remedies are generated only for
  doshas whose status is `"present"` (not `"cancelled"`, not `"absent"`).
- **Banned-word check** (`backend/rules/banned_words.py`): every yoga/dosha/reading/
  life-area text is scanned for fear-language words (word-boundary matched, so "since"
  does not trip "sin") as part of the test suite.
- **UI**: Life Areas cards show a strength bar plus an expandable "Why?" panel (chart
  facts + the full text/source of every related rule); Yogas & Doshas lists present/
  cancelled rules by default with absent ones available behind a "Show absent" toggle;
  Remedies has a per-tier checklist (checkbox + day-streak) persisted in the browser's
  `localStorage` only - never sent to the server.
- **Known gap**: `supporting_factors`/`challenging_factors` strings inside life-area
  summaries (e.g. "Saturn (debilitation)") are generated in English only; the rest of
  the Phase 2 UI (ratings, status badges, rule text) is fully bilingual.

## Phase 3: Transits, Monthly Forecast, Daily Panchang

### Transits (`backend/forecast`)
- **Daily positions** are sampled at noon UTC per day (`daily_positions.py`). This is
  day-level forecasting, so ingress/station/nakshatra-change dates are accurate to the
  day, which is what a monthly/yearly view needs.
- **Sign ingresses, retrograde/direct stations, nakshatra changes** (`events.py`) are
  found by detecting day-to-day transitions in that series. Stations are read from the
  real speed-in-longitude (see the Phase 3 fix noted under Astronomy above); Rahu/Ketu
  are excluded since this engine treats them as permanently retrograde, and nakshatra
  changes are tracked only for the slow grahas (Jupiter, Saturn, Rahu, Ketu). The
  Moon's ingresses are filtered out of "key dates" - it changes sign every ~2.5 days,
  too often to be a notable date next to the slower grahas. `dasha_changes` adds
  mahadasha/antardasha start dates in range.
- **Gochar** (`gochar.py`) reports, for every graha, its house from the natal Moon and
  from the natal lagna, whether that house is classically favourable, and whether
  **Vedha** (obstruction) cancels it. **Confidence note**: the favourable-house table is
  the standard one reproduced in essentially every Jyotish text and software package and
  is solid; the Vedha pair table is considerably less standardised across texts, and
  this implementation should be treated as illustrative and verified by an astrologer
  before being relied on - it is flagged for priority review ahead of the rest of the
  `needs_review` material.
- **Ashtakavarga transit strength** (`ashtakavarga_transit.py`) looks up the natal BAV
  bindus of the transiting graha for the sign it currently occupies, plus that sign's
  SAV - the natal grids are fixed at birth, which is what classical transit practice
  reads against. This is now meaningful because the Ashtakavarga engine itself was
  corrected to the real 0-8 / 0-56 scale (see Strength and Ashtakavarga above).
- **Sade Sati and Dhaiya/Kantaka Shani** (`sade_sati.py`) are derived from Saturn's
  actual sign over a lifetime horizon (default 100 years), not the usual flat
  "2.5 years per phase" estimate, so boundaries follow Saturn's real, unequal, and
  retrograde-interrupted sign durations - a retrograde re-entry near a cusp correctly
  shows as separate periods. The scan steps 5 days and bisects to the exact transition
  day; `test_sade_sati_coarse_scan_matches_a_brute_force_daily_scan` pins this against a
  day-by-day scan over a 20-year window.
- **Jupiter-Saturn double transit** (`jupiter_saturn_double_transit.py`) flags date
  ranges where both Jupiter and Saturn simultaneously influence the same house from the
  natal lagna, by occupation or their classical full aspects (Jupiter 5/7/9,
  Saturn 3/7/10).

### Monthly scoring engine (`monthly_score.py`, weights in `weights.py`)
For each month and life area, four inputs are combined, weighted by `weights.py`
(natal 0.35 / dasha 0.25 / transit 0.30 / Sade Sati 0.10 - these must sum to 1.0,
asserted at import):
1. **Natal promise** - the Phase 2 life-area `strength_score` ("you cannot get what the
   chart doesn't promise").
2. **Dasha** - whether the active mahadasha/antardasha lord is this area's house lord or
   karaka (positive), or a dusthana lord (negative). *Pratyantardasha is not included:
   the Phase 1 engine does not compute that level yet (noted under Vimshottari above).*
3. **Transit** - gochar favourability (after Vedha) for the area's house lord and
   karakas, their Ashtakavarga transit bindus (5+ positive, 2 or fewer negative), and a
   bonus when a Jupiter-Saturn double transit falls on the area's house.
4. **Sade Sati / Dhaiya** - a dampening applied while a phase is active (peak phase
   weighted heaviest), treated as a general life-circumstances factor rather than tied
   to one house.

Output per area per month: score (clipped to -2..+2), label, the **top 3 reasons ranked
by their actual weighted contribution** (not by text length or rule order), and that
month's key dates. **The agreement rule**: a "supportive" or "challenging" label is only
used when at least two of {natal promise, dasha, transit} agree in sign with the overall
score; otherwise the label softens to "mixed", regardless of how large the score is.
`test_two_of_three_agreement_rule_softens_the_label` tests this directly.

### Daily (`daily.py`)
- Rahu Kaal, Yamaganda, and Gulika Kaal come from splitting sunrise-to-sunset into 8
  equal parts and taking the weekday's segment; Abhijit Muhurta is the 8th of 15 equal
  muhurtas across the same span. The weekday-to-segment tables are the ones used by
  common panchang calculators (`needs_review`). These depend on a real sunset, which is
  why the sunrise/sunset fix described above was needed.
- **Tara Bala** counts from the natal Moon's nakshatra to the day's Moon nakshatra and
  maps the count onto the 9-fold Tara cycle (Janma..Parama Mitra) with good/caution/avoid
  quality. **Chandra Bala** is the transiting Moon's house from the natal Moon, read as
  good in 1/3/6/7/10/11 - the same house set as the Moon's gochar row, as classically.

### Performance note
pyswisseph runs roughly 10x slower on a worker thread than on the main thread, and
FastAPI runs sync endpoints in a threadpool - so ephemeris call count matters much more
in the API than a local script suggests. The lifetime Sade Sati scan originally sampled
all nine grahas every day for a century and took ~16s per request on the server; the
single-graha, 5-day-step, bisect-refined version takes ~0.5s. `/api/forecast/monthly`
(12 months) now responds in ~1.3s rather than ~16.6s, which matters on Render's free
plan in particular.

## Phase 4: Rectification, Matching, Report, Hindi, Numerology

### Birth-time rectification (`backend/rectification`)
- For each candidate minute across the stated window the engine recomputes only what
  actually moves inside an hour: the lagna (and therefore every house and house lord),
  the D9/D10 lagnas, and the Vimshottari balance (the Moon travels ~0.5 deg/hour and the
  balance is proportional to its position within the birth nakshatra, so an hour can
  shift a mahadasha by months). Slow-graha positions are sampled once per event date,
  not per candidate.
- A candidate scores when the dasha lord running at an event's date rules, or is a karaka
  for, that event's houses **as counted from that candidate's lagna**, and when the
  Jupiter/Saturn transits of that date touch those houses. Event-to-house significations
  are in `docs/RULES.md`.
- Candidates are grouped by what actually distinguishes them (lagna, D9, D10, Moon
  nakshatra, birth mahadasha) and reported as time *ranges*, because adjacent minutes
  usually produce the identical chart - ranking raw minutes returned three copies of the
  same answer.
- `confidence` is deliberately conservative: when the whole window ties, it says the
  events do not distinguish a birth time at all rather than presenting the first minute
  as a finding. Nothing overwrites the user's recorded time; the response carries no
  "corrected time" field, only ranked candidates and the readings that differ between
  them.

### Kundli Milan (`backend/matching`)
- Ashtakoota with the classical Nadi and Bhakoot exceptions, evaluated only when the
  koota actually scored zero. Two kootas (Vashya, Yoni) use a declared simplification -
  see `docs/RULES.md` for exactly what and why.
- Manglik is compared for both charts **after** each chart's cancellations have run, so a
  cancelled Manglik is not presented as active.
- Beyond the guna count: the 7th house and its lord, the marriage karakas (Venus,
  Jupiter) with their afflictions, both D9 lagnas, and the running dashas.
- Wording is bound by the principles: the module describes what supports the pairing and
  what to give attention to, and never advises for or against a marriage. A test asserts
  the output contains no fear words and no "do not marry"-style phrasing.

### PDF report
The report is produced through the **browser's own print pipeline** (a print-styled
view plus `window.print()`), not a server-side renderer. Two reasons, both load-bearing:
Devanagari needs complex text shaping (conjuncts and matras) that the pure-Python PDF
libraries do not perform - they would emit broken Hindi - and a headless browser on the
server would not fit the 512 MB free tier the deployment targets. The browser shapes
Devanagari correctly and costs the server nothing.

### Hindi
Every narrative string the API emits is now a `<field>_en` / `<field>_hi` pair, including
the life-area factors, forecast reasons, and remedy reasons that were English-only
through Phases 2-3. `backend/tests/test_bilingual.py` walks the real payloads of every
endpoint *and* the rule/remedy source data and fails if any English string has lost its
Hindi counterpart - it caught six dosha rules that had shipped without Hindi since
Phase 2, and the mantra meanings.

### Numerology (`backend/numerology`)
Chaldean name/birth/destiny numbers. Clearly labelled as a separate system that feeds
nothing else in the app. The letter table and arithmetic are exact; the compound-number
readings (10-52) are left empty rather than invented, and the API reports how many of the
43 are filled so the gap stays visible.

### Principle implemented this phase
"Health / legal / money topics show a note to consult a qualified professional" had never
been implemented. The health and wealth life areas now carry a bilingual
`professional_advice` note, shown in the UI and in the report, and a test asserts it is
present.

## Phase 5: KP, Ask Your Chart, Accounts, Production

### KP mode (`backend/kp`)
- Placidus cusps computed under the KP (Krishnamurti) ayanamsa. House membership walks
  the cusps rather than dividing by sign, because Placidus houses are unequal - a planet
  can sit in one sign and a different house than whole-sign would give.
- **Star / sub / sub-sub lords** subdivide each nakshatra among the nine Vimshottari
  lords in proportion to their dasha years, starting from the nakshatra lord, then
  subdivide the sub the same way. Boundaries are computed from a running total of
  *years* rather than by adding float widths successively; an exhaustive test over 1,080
  longitudes caught the accumulate-and-compare version failing on positions that landed
  exactly on a boundary.
- **Significators**, the standard four levels per house: planets in the star of the
  house's occupants (A), the occupants (B), planets in the star of the house lord (C),
  the house lord (D).
- **Ruling planets**: day lord plus the sign, star and sub lords of the Moon and
  ascendant.
- KP is a separate endpoint and a separate tab. It is not merged into the Parashari
  output, because reading one system's houses with the other's significators is exactly
  the mistake the separation prevents.

### Ask Your Chart (`backend/ask`)
Retrieval, not generation. The chart, its rule results, remedies and forecast are
flattened into a fact index; a question is matched against those facts by tag and token;
and the answer is a fixed preface plus **the verbatim text of the facts it cites**. No
free text is generated, so the engine cannot invent an astrological claim - a test
asserts every answered reply literally contains the text of each fact it cites.

- When nothing clears the relevance bar it says the data does not support an answer
  rather than guessing.
- Fixed refusals that never consult the chart: **longevity** (classical texts treat it
  as something no reading should pronounce on), **medical decisions**, and
  **legal/financial decisions** - each redirects to the relevant professional.
- Gemstone questions are routed to a response that states gemstones are optional, come
  after the free remedies, and need a qualified astrologer - never a purchase push.
- Health and money answers append the professional-advice note.
- A 50-question evaluation set (`backend/ask/eval_questions.json`) pins the expected
  behaviour of each category, plus cross-cutting properties: every answer carries
  citations into real facts, no answer contains fear language, and every reply is
  bilingual.
- Hindi questions needed their own refusal patterns - "क्या मुझे ... चाहिए?" has no
  "should I", so a single English-shaped regex silently missed every Devanagari phrasing
  until the eval set caught it.

### Accounts and privacy (`backend/accounts`)
- Optional magic-link sign-in. Links expire in 15 minutes and work once; **only SHA-256
  hashes** of links and session tokens are stored, so a database leak cannot be replayed
  into a session.
- **Field-level encryption** (Fernet) on every birth field of a saved profile, applied
  before the row is written. A test opens the raw SQLite file and asserts the name,
  date, time, place and coordinates do not appear in it. `ENCRYPTION_KEY` comes from the
  environment; without it a derived development key is used and
  `encryption_is_production_ready()` reports false.
- One-click delete removes the user, every profile and every session (cascades), plus
  any outstanding magic links. JSON export returns everything held.
- Error reports are scrubbed of birth data, emails and tokens before leaving the server,
  and monitoring is entirely off without a `SENTRY_DSN`.

### Production (`backend/api/runtime.py`)
- **Chart cache**: an LRU keyed on a hash of the birth inputs. Charts are a pure
  function of those inputs, so repeat requests - including the forecast endpoints
  rebuilding the same chart - are served from memory. Birth data is never used as a key
  or logged.
- **Rate limiting**: fixed-window per client, exempting `/health` and `/docs`.
- Both are per-process by design for a single free-tier instance, and say so.
- Measured chart computation: 23 ms median on a worker thread (p95 27 ms) against a
  300 ms target; cache hits 0.02 ms.

### Pre-launch
- `backend/scripts/export_review_samples.py` produces 30 anonymised readings spread
  across eras, hemispheres and lagnas, each with reviewer prompts, for expert review.
  Output is gitignored - it is for reviewers, not the repository.
- `backend/tests/test_principles_audit.py` mechanically audits every principle that can
  be checked: fear language, gemstone rule, free-remedies-first, dosha cancellations,
  no invented chapter/verse, professional-advice notes, no upsell language, no trackers
  or analytics dependencies, encrypted birth fields, AGPL licence, and bilingual parity.

## Pre-launch audit additions

### Scanning Hindi for fear language
The "no fear language" guard ran only an English word list for four phases, while roughly
half the text it was handed was Devanagari - so a Hindi fear word would have shipped even
though its English counterpart was banned. `backend/rules/banned_words.py` now carries a
Hindi list with its own matching rule, because a naive substring scan is wrong in three
ways that all occur in this codebase's real text:

- **No usable word boundaries.** `नाश` ("destruction") sits inside `कल्पनाशील`
  ("imaginative"), and `मृत्यु` sits inside `महामृत्युंजय`, the name of an auspicious
  healing mantra that belongs in the remedy catalogue. `\b` does not help - every
  Devanagari letter is a word character - so a match must instead be required not to be
  flanked by Devanagari.
- **Technical vocabulary overlaps with fear vocabulary.** `पाप` means "sin", but
  `पाप ग्रह` is the classical term for a malefic planet and `पाप कर्तरी योग` is a yoga's
  name. Banning the word would force mistranslation of standard terminology, so the
  established terms are masked before scanning.
- **Negation flips the meaning.** `निश्चित दुर्भाग्य नहीं` - "not certain misfortune" -
  is exactly the calm framing the principle asks for, while the bare word would be a
  violation. Those words are flagged only when the clause does not negate them.

All three cases are pinned by tests, so a future simplification of the scanner fails
rather than quietly producing false positives. The audit also walks `*_en`/`*_hi` keys
generically instead of naming fields, after the hand-written collector was found to be
scanning `supporting_factors_en` but not `_hi`.

### Failing closed on the encryption key
The development encryption key is derived from a constant in public source. Reporting it
as "not production ready" was not enough: a deploy with `ENVIRONMENT=production` and no
`ENCRYPTION_KEY` would still have started and encrypted real birth data with a key anyone
could reproduce. `encrypt()` now raises in that configuration and the API refuses to
start, while development keeps working with no key set.

### The AGPL source offer
AGPL section 13 requires that anyone interacting with the program over a network be
offered its corresponding source. That is a visible "Source code" link in the footer of
every page, driven by `NEXT_PUBLIC_SOURCE_URL`. When it is unset the link does not quietly
disappear - it points at `/about`, which says the URL is unconfigured and that the
operator must publish the source. `/about` also records that the Swiss Ephemeris is used
under its AGPL option rather than a commercial licence, which is the reason this project
is AGPL at all.

## The API contract between backend and frontend

The two halves deploy independently - Vercel on a push, Render on its own schedule - so
after every release there is a window where a new frontend is talking to an old backend,
or the reverse. This happened for real: the frontend shipped expecting `plain_summary`
while the API was two commits behind. It degraded rather than broke only because that
one read happened to be guarded; roughly thirty others were not, and renaming any of
them would have white-screened the live site.

`backend/tests/test_api_contract.py` is the guard. It lists every field the frontend
reads and fails if one disappears, so a rename breaks on the developer's machine rather
than in front of a user. It was validated by actually renaming `lagna.sign` and
confirming 38 checks failed.

**Rules for changing the API**

1. **Adding a field is always safe.** An older frontend ignores it.
2. **Removing or renaming is a two-step job, never one.** Add the new name; move the
   frontend and deploy that; remove the old name in a later release. Delete the field's
   line from the contract test in the same commit that removes the last frontend read of
   it - never before.
3. **Deploy the backend first.** An additive backend change is safe for the old
   frontend; a frontend expecting a field the backend has not shipped is not.
4. **Treat every new field as optional in the frontend.** `frontend/e2e/degradation.js`
   strips fields from the response to simulate an older backend and asserts the page
   still renders. That test found a real bug: with `plain_summary` absent, the "Current
   period" card fell back to `mahadashas[0]` - the period the person was *born* into -
   so the fallback now does the same lookup client-side.

**What this does not cover.** Render's free plan runs a single instance, so a backend
deploy takes the API down for roughly 30-60 seconds; there is no health-gated rollout
below the paid plans. The frontend already absorbs this - `fetchWithWakeRetry` retries
for 90 seconds behind a "waking up" message, and a chart already on screen lives in
browser memory - so a user mid-session sees a pause, not an error. The contract is about
*shape*, which is the failure that cannot be retried away.


## Why the forecast was slow, and what actually fixed it

The monthly forecast took about two seconds over HTTP while the same work measured
190 ms in-process. Three things were going on, and only the third mattered much.

**1. It scanned a century to answer a question about twelve months.** `sade_sati.compute`
defaults to a whole-life horizon, which is right for the Sade Sati page but absurd for
a 12-month forecast - it was 58% of the forecast's total time and about 7,600 ephemeris
calls. It now takes an optional window and scans only that, plus a ten-year lookback so
a period already in progress still reports its real start date. 570 ms -> 185 ms.
`backend/tests/test_sade_sati_window.py` proves the windowed scan gives identical
answers across five charts and six decades.

**2. Nothing cached it.** Three tabs - This Month, Year Ahead and Report - all ask for
the same twelve months, and each paid in full. There is now a forecast cache alongside
the chart cache, on the same reasoning: a pure function of its inputs. Repeat requests
go from 1.9 s to 6 ms.

**3. The real culprit: FastAPI runs sync `def` endpoints in a threadpool, and
pyswisseph is about ten times slower on a worker thread.** That penalty was swamping
everything - it turned 190 ms of work into 1.8 seconds. Declaring the compute-heavy
endpoints `async def` runs them on the event loop instead:

| Endpoint | sync `def` | `async def` |
|---|---|---|
| `POST /api/forecast/monthly` | 1.93 s | **0.22 s** |
| `POST /api/ask` | 1.58 s | **0.23 s** |

The threadpool was buying nothing: this work is GIL-bound, so it was never running in
parallel, only slower. An `async def` endpoint doing blocking work does occupy the
event loop for its duration, but 0.2 s of that is plainly better than 1.9 s in a thread
that blocked everything else anyway, and `/health` still answers in 6 ms alongside it.

**Account endpoints deliberately stay sync `def`** - they do blocking database work,
which genuinely belongs in a threadpool. `backend/tests/test_endpoint_concurrency.py`
pins both halves of that split, and re-measures the threadpool penalty so the whole
arrangement can be revisited if pyswisseph ever changes.
