"""Fear-language / fatalistic words banned from any user-facing rule, reading, or
remedy text, per the "no fear language" product principle."""
from __future__ import annotations

import re

BANNED_WORDS = (
    "death", "die", "dying", "disaster", "ruin", "ruined", "curse", "cursed",
    "guaranteed", "doomed", "catastrophe", "tragedy", "fatal", "destroy",
    "destruction", "hopeless", "punishment", "sin", "evil", "demon",
)


def find_banned_words(text: str) -> list[str]:
    lowered = text.lower()
    return [word for word in BANNED_WORDS if re.search(rf"\b{re.escape(word)}\b", lowered)]
