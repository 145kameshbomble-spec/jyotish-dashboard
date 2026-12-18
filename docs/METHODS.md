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

## Strength and Ashtakavarga
- Shadbala components are represented as sthana, dig, kala, chesta, naisargika and drik values.
- Components are summed and converted to rupas by division by 60.
- Required minimum rupas are traditional Parashari working defaults and should be reviewed against the chosen source edition.
- Ashtakavarga implementation supplies all seven BAVs and SAV as bindu grids. The bindu maps are provisional; source_status = needs_review.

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
