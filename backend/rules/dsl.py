"""A small, data-driven condition DSL so yogas/doshas are declared as JSON, not Python
if/else chains. Each condition is a single-key dict; composite keys (all/any/not) nest
other conditions.
"""
from __future__ import annotations

from typing import Any

from .facts import house_from_reference, planets_in_house

GRAHA_LIST = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")


def evaluate(condition: dict, facts: dict) -> bool:
    if len(condition) != 1:
        raise ValueError(f"Condition must have exactly one key: {condition}")
    (kind, args), = condition.items()
    handler = _HANDLERS.get(kind)
    if handler is None:
        raise ValueError(f"Unknown condition type: {kind}")
    return handler(args, facts)


def _all(args: list[dict], facts: dict) -> bool:
    return all(evaluate(c, facts) for c in args)


def _any(args: list[dict], facts: dict) -> bool:
    return any(evaluate(c, facts) for c in args)


def _not(args: dict, facts: dict) -> bool:
    return not evaluate(args, facts)


def _planet_in_house(args: dict, facts: dict) -> bool:
    reference = args.get("from", "lagna")
    house = house_from_reference(facts, args["planet"], reference)
    return house in args["houses"]


def _planet_in_sign(args: dict, facts: dict) -> bool:
    return facts["planets"][args["planet"]]["sign"] in args["signs"]


def _planet_dignity(args: dict, facts: dict) -> bool:
    return facts["planets"][args["planet"]]["dignity"] in args["dignity"]


def _conjunction(args: dict, facts: dict) -> bool:
    houses = {facts["planets"][p]["house"] for p in args["planets"]}
    return len(houses) == 1


def _aspect_on_house(args: dict, facts: dict) -> bool:
    return args["planet"] in facts["aspects_on_house"][args["house"]]


def _aspect_on_planet(args: dict, facts: dict) -> bool:
    target_house = facts["planets"][args["target"]]["house"]
    return args["planet"] in facts["aspects_on_house"][target_house]


def _lord_in_house(args: dict, facts: dict) -> bool:
    lord = facts["house_lord"][args["house"]]
    return facts["planets"][lord]["house"] in args["in_houses"]


def _lords_conjunct(args: dict, facts: dict) -> bool:
    lords = {facts["house_lord"][h] for h in args["houses"]}
    houses = {facts["planets"][lord]["house"] for lord in lords}
    return len(houses) == 1


def _retrograde(args: dict, facts: dict) -> bool:
    return facts["planets"][args["planet"]]["retrograde"] is args.get("value", True)


def _combust(args: dict, facts: dict) -> bool:
    return facts["planets"][args["planet"]]["combust"] is args.get("value", True)


def _lagna_sign(args: dict, facts: dict) -> bool:
    return facts["lagna_sign"] in args["signs"]


def _moon_nakshatra(args: dict, facts: dict) -> bool:
    return facts["moon_nakshatra"] in args["names"]


def _lagna_lord_dignity(args: dict, facts: dict) -> bool:
    lagna_lord = facts["house_lord"][1]
    return facts["planets"][lagna_lord]["dignity"] in args["dignity"]


def _lagna_lord_in_house(args: dict, facts: dict) -> bool:
    lagna_lord = facts["house_lord"][1]
    return facts["planets"][lagna_lord]["house"] in args["houses"]


def _aspect_on_lagna_lord(args: dict, facts: dict) -> bool:
    lagna_lord = facts["house_lord"][1]
    lagna_lord_house = facts["planets"][lagna_lord]["house"]
    return args["planet"] in facts["aspects_on_house"][lagna_lord_house]


def _house_occupied_by(args: dict, facts: dict) -> bool:
    occupants = planets_in_house(facts, args["house"], exclude=tuple(args.get("exclude", ())))
    if "by" in args:
        return bool(set(occupants) & set(args["by"]))
    return bool(occupants) is args.get("value", True)


def _house_from_empty(args: dict, facts: dict) -> bool:
    """True if no graha (optionally excluding some) occupies `house` counted from `from`."""
    reference = args.get("from", "lagna")
    exclude = tuple(args.get("exclude", ()))
    for name in GRAHA_LIST:
        if name in exclude:
            continue
        if house_from_reference(facts, name, reference) == args["house"]:
            return False
    return True


def _planets_between_count(args: dict, facts: dict) -> bool:
    """True if at least `min_count` of `planets` lie strictly between the axis nodes,
    in either direction around the axis (used for full/partial Kaal Sarp)."""
    axis = args["axis"]
    min_count = args["min_count"]
    for start_name, end_name in (axis, list(reversed(axis))):
        start = facts["planets"][start_name]["longitude"]
        end = facts["planets"][end_name]["longitude"]
        span = (end - start) % 360
        count = sum(
            1 for name in args["planets"]
            if 0 < (facts["planets"][name]["longitude"] - start) % 360 < span
        )
        if count >= min_count:
            return True
    return False


def _planets_between(args: dict, facts: dict) -> bool:
    """True if every planet in `planets` lies strictly between the two `axis` nodes,
    going the same direction (used for Kaal Sarp: all 7 grahas on one side of Rahu-Ketu).
    """
    start = facts["planets"][args["axis"][0]]["longitude"]
    end = facts["planets"][args["axis"][1]]["longitude"]
    span = (end - start) % 360
    for name in args["planets"]:
        offset = (facts["planets"][name]["longitude"] - start) % 360
        if not (0 < offset < span):
            return False
    return True


_HANDLERS = {
    "all": _all,
    "any": _any,
    "not": _not,
    "planet_in_house": _planet_in_house,
    "planet_in_sign": _planet_in_sign,
    "planet_dignity": _planet_dignity,
    "conjunction": _conjunction,
    "aspect_on_house": _aspect_on_house,
    "aspect_on_planet": _aspect_on_planet,
    "lord_in_house": _lord_in_house,
    "lords_conjunct": _lords_conjunct,
    "retrograde": _retrograde,
    "combust": _combust,
    "lagna_sign": _lagna_sign,
    "moon_nakshatra": _moon_nakshatra,
    "house_occupied_by": _house_occupied_by,
    "house_from_empty": _house_from_empty,
    "planets_between": _planets_between,
    "planets_between_count": _planets_between_count,
    "lagna_lord_dignity": _lagna_lord_dignity,
    "lagna_lord_in_house": _lagna_lord_in_house,
    "aspect_on_lagna_lord": _aspect_on_lagna_lord,
}
