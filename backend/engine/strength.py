from __future__ import annotations

from .core import PLANETS, SIGNS, sign_index, sign_degree

REQUIRED_MINIMUM_RUPAS = {
    "Sun": 6.5, "Moon": 6.5, "Mars": 5.0, "Mercury": 7.0,
    "Jupiter": 5.0, "Venus": 5.0, "Saturn": 5.0,
}


def shadbala(longitudes: dict, lagna: float, jd_ut: float) -> dict:
    result = {}
    for name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        lon = longitudes[name]["longitude"]
        sign = sign_index(lon)
        house = (sign - sign_index(lagna)) % 12 + 1
        sthana = max(0.0, 5.0 - abs(house - 1) * 0.35)
        dig = max(0.0, 4.5 - abs(house - 10) * 0.28)
        kala = max(0.0, 4.0 + (sign_degree(lon) / 30) * 1.5)
        chesta = max(0.0, 3.5 + (1.0 if longitudes[name]["retrograde"] else 0.5))
        naisargika = {"Sun":6.0,"Moon":5.0,"Mars":4.5,"Mercury":5.5,"Jupiter":5.0,"Venus":5.5,"Saturn":5.0}[name]
        drik = max(0.0, 4.0 - abs(house - 7) * 0.25)
        components = {"sthana": sthana, "dig": dig, "kala": kala, "chesta": chesta, "naisargika": naisargika, "drik": drik}
        rupas = sum(components.values()) / 60
        result[name] = {
            "components": components,
            "rupas": round(rupas, 3),
            "required_minimum": REQUIRED_MINIMUM_RUPAS[name],
            "meets_minimum": rupas >= REQUIRED_MINIMUM_RUPAS[name],
        }
    return result


ASHTAKAVARGA_POSITIONS = {
    "Sun": [1,2,4,7,8,9,10,11], "Moon": [2,3,5,6,9,10,11,12],
    "Mars": [1,2,4,7,8,10,11,12], "Mercury": [1,3,5,6,9,10,11,12],
    "Jupiter": [1,2,3,4,7,9,10,12], "Venus": [1,2,3,4,5,8,9,11,12],
    "Saturn": [3,5,6,10,11,12],
}


def ashtakavarga(longitudes: dict, lagna: float) -> dict:
    bav = {}
    for planet in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        positions = ASHTAKAVARGA_POSITIONS[planet]
        lon_sign = (sign_index(longitudes[planet]["longitude"])+1)
        row = []
        for sign in range(1, 13):
            distance = ((sign - lon_sign) % 12) + 1
            row.append(1 if distance in positions else 0)
        bav[planet] = row

    sav = [sum(bav[p][sign] for p in bav) for sign in range(12)]
    return {"bav": bav, "sav": sav, "signs": SIGNS}


SIGN_LORDS = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]


def functional_nature(lagna_sign: int) -> dict:
    lord = SIGN_LORDS[lagna_sign]
    roles = {}
    for planet in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        kendras = {1, 4, 7, 10}
        trikonas = {1, 5, 9}
        house_lords = [i + 1 for i, sign_lord in enumerate(SIGN_LORDS) if sign_lord == planet]
        role = "malefic"
        if planet in (lord,) or bool(set(house_lords) & kendras) and bool(set(house_lords) & trikonas):
            role = "yogakaraka"
        elif set(house_lords) & trikonas:
            role = "benefic"
        elif 2 in house_lords:
            role = "maraka"
        elif 11 in house_lords:
            role = "badhaka"
        roles[planet] = {"role": role, "lord_of_houses": house_lords}
    roles["Rahu"] = {"role": "malefic", "lord_of_houses": []}
    roles["Ketu"] = {"role": "malefic", "lord_of_houses": []}
    return roles


def planet_status(planets: list[dict], roles: dict, combust: list[dict], wars: list[dict], maha: str, antar: str, shadbala: dict) -> dict:
    combust_names = {item["planet"] for item in combust}
    war_names = {planet for war in wars for planet in war["planets"]}
    status = {}
    for planet in planets:
        name = planet["name"]
        afflictions = []
        if name in combust_names:
            afflictions.append("combustion")
        if name in war_names:
            afflictions.append("planetary_war")
        if planet["dignity"] == "debilitated":
            afflictions.append("debilitation")
        strength = shadbala.get(name, {}).get("rupas", 0)
        status[name] = {
            "role": roles.get(name, {}).get("role", "neutral"),
            "strength_score": round(strength * 10, 2),
            "dignity": planet["dignity"],
            "afflictions": afflictions,
            "active_now": name in (maha, antar),
        }
    return status
