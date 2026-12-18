from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo as TzInfo

import swisseph as swe

from .core import julian_day_utc, nakshatra_for, sidereal_longitudes

YOGAS = [
    "Vishkumbha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma",
    "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra",
    "Siddhi", "Vyatipata", "Variyan", "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha",
    "Shukla", "Brahma", "Indra", "Vaidhriti",
]
VARAS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
KARANAS = ["Kimstughna", "Bava", "Balava", "Kaulava", "Taitila", "Garija", "Vanija", "Vishti"]


def _sun_event(jd_ut: float, latitude: float, longitude: float, calc_flag: int, fallback_hour: int) -> datetime:
    try:
        result = swe.rise_trans(jd_ut, swe.SUN, calc_flag, (longitude, latitude, 0), swe.FLG_SWIEPH)
        y, m, d, hour = swe.revjul(result[1][0])
        whole_hour = int(hour)
        minutes = int((hour - whole_hour) * 60)
        seconds = int((((hour - whole_hour) * 60) - minutes) * 60)
        return datetime(y, m, d, whole_hour, minutes, seconds, tzinfo=timezone.utc)
    except Exception:
        # Polar latitudes etc., where a rise/set may not occur that day.
        y, m, d, _hour = swe.revjul(jd_ut)
        return datetime(y, m, d, fallback_hour, 0, tzinfo=timezone.utc)


def sunrise_sunset(jd_ut: float, latitude: float, longitude: float) -> tuple[datetime, datetime]:
    """Sunrise/sunset found by searching forward from `jd_ut`. Note: swe.rise_trans
    finds the NEXT occurrence after the given moment - if `jd_ut` is already after
    that civil day's sunrise, this returns the FOLLOWING day's sunrise. Use
    `sunrise_sunset_for_local_date` when you specifically want a given civil day's
    sunrise/sunset regardless of what time within that day the reference moment is.
    """
    sunrise = _sun_event(jd_ut, latitude, longitude, swe.CALC_RISE, fallback_hour=6)
    sunset = _sun_event(jd_ut, latitude, longitude, swe.CALC_SET, fallback_hour=18)
    return sunrise, sunset


def sunrise_sunset_for_local_date(local_date, zone: TzInfo, latitude: float, longitude: float) -> tuple[datetime, datetime]:
    """Sunrise/sunset for a specific civil day at this location, found by searching
    forward from that day's local midnight - which is always before sunrise - rather
    than from an arbitrary reference moment within the day (which, if already past
    sunrise, would otherwise return the following day's sunrise instead)."""
    local_midnight = datetime(local_date.year, local_date.month, local_date.day, 0, 0, tzinfo=zone)
    jd_midnight = julian_day_utc(local_midnight.astimezone(timezone.utc))
    sunrise = _sun_event(jd_midnight, latitude, longitude, swe.CALC_RISE, fallback_hour=6)
    sunset = _sun_event(julian_day_utc(sunrise), latitude, longitude, swe.CALC_SET, fallback_hour=18)
    return sunrise, sunset


def panchang(jd_ut: float, latitude: float, longitude: float, birth_utc: datetime, zone: TzInfo) -> dict:
    sidereal = sidereal_longitudes(jd_ut)
    moon = sidereal["Moon"]["longitude"]
    sun = sidereal["Sun"]["longitude"]

    moon_tropical = (moon + swe.get_ayanamsa_ut(jd_ut)) % 360
    sun_tropical = (sun + swe.get_ayanamsa_ut(jd_ut)) % 360
    tithi_index = int(((moon_tropical - sun_tropical) % 360) // 12)
    paksha = "Shukla" if tithi_index < 15 else "Krishna"
    tithi_number = tithi_index % 15 + 1

    nak = nakshatra_for(moon)
    yoga_index = int(((moon_tropical + sun_tropical) % 360) // (360 / 27))
    half_tithi = int(((moon_tropical - sun_tropical) % 360) // 6)
    karana_name = KARANAS[half_tithi % 8]

    local_date = birth_utc.astimezone(zone).date()
    sunrise_utc, sunset_utc = sunrise_sunset_for_local_date(local_date, zone, latitude, longitude)
    # The Vedic day runs sunrise-to-sunrise: a birth before this calendar day's sunrise
    # belongs to the previous Vedic day. Shift the LOCAL date, not the UTC moment -
    # subtracting a day from birth_utc directly broke whenever the local calendar date
    # and UTC calendar date differ (e.g. an early-morning IST birth already shows as
    # the previous day in UTC, so subtracting another day overshot by one).
    vara_date = local_date if birth_utc >= sunrise_utc else local_date - timedelta(days=1)

    return {
        "tithi": {"number": tithi_number, "name": f"{paksha} {tithi_number}", "paksha": paksha},
        "vara": VARAS[(vara_date.weekday() + 1) % 7],
        "nakshatra": nak["name"],
        "pada": nak["pada"],
        "nakshatra_lord": nak["lord"],
        "yoga": YOGAS[yoga_index],
        "karana": karana_name,
        "sunrise_utc": sunrise_utc.isoformat(),
        "sunset_utc": sunset_utc.isoformat(),
    }
