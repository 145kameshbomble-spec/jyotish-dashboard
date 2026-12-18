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
- Place search uses GeoNames `cities15000.txt` downloaded once into `backend/data`.

## Birth-Time Sensitivity
- The engine recalculates Lagna, D9/D10 Lagna and Moon nakshatra at configurable minutes before/after birth.
- Results are warnings, not automated birth-time changes.
