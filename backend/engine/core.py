from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo
from pathlib import Path
from typing import Iterable

import swisseph as swe

EPHE_PATH = Path(__file__).resolve().parents[1] / "data" / "ephe"
swe.set_ephe_path(str(EPHE_PATH))

PLANETS = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mars": swe.MARS,
    "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER,
    "Venus": swe.VENUS,
    "Saturn": swe.SATURN,
}
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu",
    "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta",
    "Chitra", "Swati", "Vishakha", "Anula", "Jyeshtha", "Mula", "Purva Ashadha",
    "Uttara Ashadha", "Shravana", "Dhanishtha", "Shatabhisha", "Purva Bhadrapada",
    "Uttara Bhadrapada", "Revati",
]
NAKSHATRA_LORDS = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"] * 3
DASHA_SEQUENCE = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
DASHA_YEARS = {"Ketu":7, "Venus":20, "Sun":6, "Moon":10, "Mars":7, "Rahu":18, "Jupiter":16, "Saturn":19, "Mercury":17}


def norm360(value: float) -> float:
    return value % 360.0


def ayanamsa_id(name: str) -> int:
    return {
        "lahiri": swe.SIDM_LAHIRI,
        "raman": swe.SIDM_RAMAN,
        "kp": swe.SIDM_KRISHNAMURTI,
        "true_chitrapaksha": swe.SIDM_TRUE_CITRA,
    }.get(name.lower().replace(" ", "_"), swe.SIDM_LAHIRI)


def julian_day_utc(dt: datetime) -> float:
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return swe.julday(dt.year, dt.month, dt.day, dt.hour + dt.minute / 60 + dt.second / 3600)


def sidereal_longitudes(jd_ut: float, ayanamsa: str = "lahiri", node_type: str = "mean") -> dict:
    swe.set_sid_mode(ayanamsa_id(ayanamsa), 0, 0)
    ayanamsa_value = swe.get_ayanamsa_ut(jd_ut)
    result = {}
    for name, planet_id in PLANETS.items():
        longitude, speed = swe.calc_ut(jd_ut, planet_id, swe.FLG_SWIEPH)[0][:2]
        sidereal = norm360(longitude - ayanamsa_value)
        result[name] = {"longitude": sidereal, "latitude": float(swe.calc_ut(jd_ut, planet_id, swe.FLG_SWIEPH)[0][1]), "speed": float(speed), "retrograde": speed < 0}

    node_id = swe.MEAN_NODE if node_type.lower() == "mean" else swe.TRUE_NODE
    rahu_tropical = swe.calc_ut(jd_ut, node_id, swe.FLG_SWIEPH)[0][0]
    rahu = norm360(rahu_tropical - ayanamsa_value)
    result["Rahu"] = {"longitude": rahu, "latitude": 0.0, "speed": float(swe.calc_ut(jd_ut, node_id, swe.FLG_SWIEPH)[0][3]), "retrograde": True}
    ketu = norm360(rahu + 180)
    result["Ketu"] = {"longitude": ketu, "latitude": 0.0, "speed": result["Rahu"]["speed"], "retrograde": True}
    return result


def sign_index(longitude: float) -> int:
    return int(norm360(longitude) // 30)


def sign_degree(longitude: float) -> float:
    return norm360(longitude) % 30


def nakshatra_for(longitude: float) -> dict:
    value = norm360(longitude)
    index = int(value // (360 / 27))
    offset = value - index * (360 / 27)
    return {"index": index, "name": NAKSHATRAS[index], "lord": NAKSHATRA_LORDS[index], "pada": int(offset // (360 / 27 / 4)) + 1}


def get_lagna(jd_ut: float, latitude: float, longitude: float) -> dict:
    houses, cusps = swe.houses(jd_ut, latitude, longitude, b'P')
    lagna = norm360(houses[0] - swe.get_ayanamsa_ut(jd_ut))
    return {"longitude": lagna, "sign": SIGNS[sign_index(lagna)], "sign_index": sign_index(lagna), "degree": sign_degree(lagna)}


def bhava_cusps(lagna: float) -> list[dict]:
    lagna_sign = sign_index(lagna)
    return [{"house": i + 1, "sign": SIGNS[(lagna_sign + i) % 12], "cusp": norm360(lagna - sign_degree(lagna) + i * 30)} for i in range(12)]


def sripati_cusps(lagna: float) -> list[dict]:
    return [{"house": i + 1, "cusp": norm360(lagna + i * 30)} for i in range(12)]


def varga_sign(longitude: float, division: int) -> int:
    sign = sign_index(longitude)
    degree = sign_degree(longitude)

    if division == 1:
        result = sign
    elif division == 2:
        if sign % 2 == 0:
            result = 4 if degree < 15 else 3
        else:
            result = 3 if degree < 15 else 4
    elif division == 3:
        start = sign if sign % 2 == 0 else (sign + 8) % 12
        result = (start + int(degree // 10)) % 12
    elif division == 4:
        result = (sign + int(degree // 7.5) * 3) % 12
    elif division == 7:
        start = sign if sign % 2 == 0 else (sign + 6) % 12
        result = (start + int(degree // (30 / 7))) % 12
    elif division == 9:
        start = 0 if sign % 3 == 0 else (8 if sign % 3 == 1 else 4)
        result = (start + int(degree // (30 / 9))) % 12
    elif division == 10:
        start = sign if sign % 2 == 0 else (sign + 8) % 12
        result = (start + int(degree // 3)) % 12
    elif division == 12:
        result = (sign + int(degree // (30 / 12))) % 12
    elif division == 16:
        result = (sign + int(degree // 1.875)) % 12
    elif division == 20:
        result = (sign + int(degree // 1.5)) % 12
    elif division == 24:
        start = 0 if sign % 2 == 0 else 8
        result = (start + int(degree // 1.25)) % 12
    elif division == 27:
        start = sign if sign % 2 == 0 else (sign + 3) % 12
        result = (start + int(degree // (30 / 27))) % 12
    elif division == 30:
        if sign in (0, 4, 8):
            start = 4
        elif sign in (1, 5, 9):
            start = 3
        elif sign in (2, 6, 10):
            start = 1
        else:
            start = 10
        result = (start + int(degree // 1)) % 12
    elif division == 40:
        result = (sign + int(degree // 0.75)) % 12
    elif division == 45:
        result = (sign + int(degree // (30 / 45))) % 12
    elif division == 60:
        result = (sign + int(degree // 0.5)) % 12
    else:
        raise ValueError(f"Unsupported divisional chart D{division}")

    return int(result % 12)


def divisional_charts(longitudes: dict, lagna: float) -> dict:
    divisions = [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60]
    charts = {}
    for division in divisions:
        planets = {name: SIGNS[varga_sign(data["longitude"], division)] for name, data in longitudes.items()}
        lagna_sign = SIGNS[varga_sign(lagna, division)]
        charts[f"D{division}"] = {"lagna": lagna_sign, "planets": planets}
    return charts


SIGN_LORDS = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
EXALTATION = {"Sun":4, "Moon":1, "Mars":9,"Mercury":5,"Jupiter":3,"Venus":11,"Saturn":6}
DEBILITATION = {"Sun":10,"Moon":7,"Mars":3,"Mercury":11,"Jupiter":9,"Venus":5,"Saturn":0}
MOOLATRIKONA = {"Sun":(4,4), "Moon":(3,3), "Mars":(0,0), "Mercury":(5,5), "Jupiter":(8,8), "Venus":(6,7), "Saturn":(10,11)}
OWN_SIGNS = {"Sun":[4],"Moon":[3],"Mars":[0,7],"Mercury":[2,5],"Jupiter":[8,11],"Venus":[1,6],"Saturn":[9,10]}

NATURAL_FRIENDS = {
    "Sun":["Moon","Mars","Jupiter"], "Moon":["Sun","Mercury"], "Mars":["Sun","Moon","Jupiter"],
    "Mercury":["Sun","Venus"], "Jupiter":["Sun","Moon","Mars"], "Venus":["Mercury","Saturn"], "Saturn":["Mercury","Venus"],
}


def natural_relation(planet: str, other: str) -> str:
    if planet == other:
        return "neutral"
    friends = NATURAL_FRIENDS.get(planet, [])
    enemies = set(NATURAL_FRIENDS.get(other, []))
    if other in friends:
        return "friend"
    if planet in enemies:
        return "enemy"
    return "neutral"


def dignity(planet: str, longitude: float) -> str:
    sign = sign_index(longitude)
    if EXALTATION.get(planet) == sign:
        return "exalted"
    if DEBILITATION.get(planet) == sign:
        return "debilitated"
    if planet in MOOLATRIKONA and sign == MOOLATRIKONA[planet][0]:
        return "moolatrikona"
    if sign in OWN_SIGNS.get(planet, []):
        return "own"
    return "neutral"


def house_from(lagna_sign_index: int, planet_longitude: float) -> int:
    return (sign_index(planet_longitude) - lagna_sign_index) % 12 + 1


def planet_details(longitudes: dict, lagna: float) -> list[dict]:
    lagna_sign = sign_index(lagna)
    details = []
    for name, data in longitudes.items():
        longitude = data["longitude"]
        nak = nakshatra_for(longitude)
        sign = SIGNS[sign_index(longitude)]
        details.append({
            "name": name,
            "longitude": longitude,
            "latitude": data["latitude"],
            "speed": data["speed"],
            "retrograde": data["retrograde"],
            "sign": sign,
            "degree": sign_degree(longitude),
            "nakshatra": nak["name"],
            "pada": nak["pada"],
            "nakshatra_lord": nak["lord"],
            "house": house_from(lagna_sign, longitude),
            "dignity": dignity(name, longitude),
        })
    return details


def combustion_and_war(planets: dict) -> tuple[list[dict], list[dict]]:
    combust = []
    orbs = {"Moon":12, "Mars":17, "Mercury":14, "Jupiter":11, "Venus":10, "Saturn":15}
    sun_lon = planets["Sun"]["longitude"]
    for name in ("Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        diff = abs(norm360(planets[name]["longitude"] - sun_lon))
        diff = min(diff, 360-diff)
        orb = orbs[name]
        if name in ("Mercury", "Venus") and planets[name]["retrograde"]:
            orb += 5
        if diff <= orb:
            combust.append({"planet": name, "sun_distance": diff, "orb": orb, "retrograde": planets[name]["retrograde"]})

    wars = []
    names = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    for i, first in enumerate(names):
        for second in names[i+1:]:
            if sign_index(planets[first]["longitude"]) == sign_index(planets[second]["longitude"]):
                diff = abs(sign_degree(planets[first]["longitude"] - planets[second]["longitude"]))
                if diff <= 1:
                    wars.append({"planets":[first, second], "degree_difference": diff})
    return combust, wars


def historical_utc_offset(local: datetime, time_zone: tzinfo) -> tuple[datetime, timedelta, str]:
    aware = local.replace(tzinfo=time_zone)
    offset = aware.utcoffset() or timedelta(0)
    utc = aware.astimezone(timezone.utc)
    name = getattr(time_zone, "key", time_zone.tzname(aware) or "zone")
    return utc, offset, name


def vimshottari_dasha(moon_longitude: float, birth_utc: datetime, year_days: float = 365.25) -> dict:
    nak = nakshatra_for(moon_longitude)
    segment = 360 / 27
    elapsed_fraction = (moon_longitude % segment) / segment
    first_lord = NAKSHATRA_LORDS[nak["index"]]
    elapsed_years = elapsed_fraction * DASHA_YEARS[first_lord]
    balance = DASHA_YEARS[first_lord] - elapsed_years

    mahadashas = []
    cursor = birth_utc
    start_index = DASHA_SEQUENCE.index(first_lord)
    for n in range(9):
        lord = DASHA_SEQUENCE[(start_index + n) % 9]
        years = balance if n == 0 else DASHA_YEARS[lord]
        end = cursor + timedelta(days=years * year_days)
        antars = []
        antar_cursor = cursor
        ant_start = DASHA_SEQUENCE.index(lord)
        total_maha_days = (end - cursor).total_seconds() / 86400
        for m in range(9):
            antar_lord = DASHA_SEQUENCE[(ant_start + m) % 9]
            antar_fraction = DASHA_YEARS[antar_lord] / 120
            antar_days = total_maha_days * antar_fraction
            antar_end = antar_cursor + timedelta(days=antar_days)
            antars.append({"lord": antar_lord, "start": antar_cursor.isoformat(), "end": antar_end.isoformat()})
            antar_cursor = antar_end
        mahadashas.append({"lord": lord, "start": cursor.isoformat(), "end": end.isoformat(), "antardashas": antars})
        cursor = end

    return {"nakshatra_balance_years": balance, "mahadashas": mahadashas}


def birth_sensitive(jd_ut: float, latitude: float, longitude: float, moon: float, lagna: float, minutes: Iterable[int]) -> list[dict]:
    warnings = []
    for step in minutes:
        earlier = step < 0
        target = jd_ut + step / 1440
        lagna_earlier = get_lagna(target, latitude, longitude)
        moon_change = sign_index(sidereal_longitudes(target)["Moon"]["longitude"])
        warnings.append({
            "minutes_delta": step,
            "direction": "earlier" if earlier else "later",
            "lagna_sign": lagna_earlier["sign"],
            "d9_lagna": SIGNS[varga_sign(lagna_earlier["longitude"], 9)],
            "d10_lagna": SIGNS[varga_sign(lagna_earlier["longitude"], 10)],
            "moon_nakshatra": nakshatra_for(sidereal_longitudes(target)["Moon"]["longitude"])["name"],
            "moon_nakshatra_changed": moon_change != sign_index(moon),
        })
    return warnings
