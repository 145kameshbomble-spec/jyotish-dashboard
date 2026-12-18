from __future__ import annotations

from datetime import datetime, timedelta, timezone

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


def _sunrise(jd_ut: float, latitude: float, longitude: float) -> datetime:
    try:
        result = swe.rise_trans(jd_ut, swe.SUN, swe.CALC_RISE, (longitude, latitude, 0), swe.FLG_SWIEPH)
        y, m, d, hour = swe.revjul(result[1][0])
        whole_hour = int(hour)
        minutes = int((hour - whole_hour) * 60)
        seconds = int((((hour - whole_hour) * 60) - minutes) * 60)
        return datetime(y, m, d, whole_hour, minutes, seconds, tzinfo=timezone.utc)
    except Exception:
        y, m, d, hour = swe.revjul(jd_ut)
        return datetime(y, m, d, 6, 0, tzinfo=timezone.utc)


def panchang(jd_ut: float, latitude: float, longitude: float, birth_utc: datetime) -> dict:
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

    sunrise_utc = _sunrise(jd_ut, latitude, longitude)
    sunset_utc = sunrise_utc + timedelta(hours=12)
    vara_date = birth_utc
    if birth_utc < sunrise_utc:
        vara_date = birth_utc - timedelta(days=1)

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
