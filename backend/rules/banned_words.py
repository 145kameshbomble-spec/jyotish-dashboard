"""Fear-language / fatalistic words banned from any user-facing rule, reading, or
remedy text, per the "no fear language" product principle.

Hindi is scanned with its own list and its own matching rule, not by translating the
English one. Three things make a naive Devanagari substring scan wrong, and all three
occur in this codebase's real text:

* **No usable word boundaries.** `नाश` ("destruction") sits inside `कल्पनाशील`
  ("imaginative"), and `मृत्यु` sits inside `महामृत्युंजय` - the name of an auspicious
  healing mantra that belongs in the remedy catalogue. Python's `\\b` does not help,
  because every Devanagari letter is a word character, so matches must instead be
  required not to be flanked by Devanagari.
* **Technical vocabulary overlaps with fear vocabulary.** `पाप` means "sin", but
  `पाप ग्रह` is simply the classical term for a malefic planet and `पाप कर्तरी योग`
  is a yoga's actual name. Banning the word would force mistranslation of standard
  jyotish terminology.
* **Negation flips the meaning.** `निश्चित दुर्भाग्य नहीं` - "not certain misfortune" -
  is precisely the calm, non-fatalistic framing the principle asks for, while the same
  word unqualified would be a violation.
"""
from __future__ import annotations

import re

BANNED_WORDS = (
    "death", "die", "dying", "disaster", "ruin", "ruined", "curse", "cursed",
    "guaranteed", "doomed", "catastrophe", "tragedy", "fatal", "destroy",
    "destruction", "hopeless", "punishment", "sin", "evil", "demon",
)

# Unambiguously fatalistic in any context.
HINDI_BANNED_WORDS = (
    "मौत",        # death
    "विनाश",      # annihilation
    "बर्बाद",     # ruined
    "तबाह",       # devastated
    "श्राप",      # curse
    "अभिशाप",     # curse
    "विपत्ति",    # calamity
    "अनिष्ट",     # calamity / evil outcome
    "भयंकर",      # terrible, dreadful
    "असाध्य",     # incurable
    "राक्षस",     # demon
    "निराशाजनक",  # hopeless
)

# Acceptable only when the sentence negates them. Flagged otherwise.
HINDI_BANNED_UNLESS_NEGATED = (
    "दुर्भाग्य",  # misfortune - fine as "निश्चित दुर्भाग्य नहीं", not fine bare
    "घातक",       # fatal/deadly
)

# Established jyotish vocabulary and mantra names that contain, or read like, a banned
# word. These are matched before the banned words and exempt the span they cover.
HINDI_TECHNICAL_TERMS = (
    "पाप ग्रह",       # malefic planet (the standard term)
    "पाप कर्तरी",     # the name of the yoga
    "पापी ग्रह",
    "महामृत्युंजय",   # the healing mantra
    "मृत्युंजय",
)

_DEVANAGARI = r"ऀ-ॿ"
_NEGATION = re.compile(r"नहीं|न ही|नहि")
# How far after a flagged word to look for a negation. Hindi puts नहीं at the end of the
# clause, so this spans a clause, not a word or two.
_NEGATION_WINDOW = 40


def find_banned_words(text: str) -> list[str]:
    """English fear words present in `text`, matched on whole words."""
    lowered = text.lower()
    return [word for word in BANNED_WORDS if re.search(rf"\b{re.escape(word)}\b", lowered)]


def _mask_technical_terms(text: str) -> str:
    """Blank out established terminology so a banned word inside it is not re-reported."""
    for term in HINDI_TECHNICAL_TERMS:
        text = text.replace(term, " " * len(term))
    return text


def _whole_word(word: str) -> re.Pattern[str]:
    # Not preceded or followed by another Devanagari character, so the word stands alone
    # rather than being a fragment of a longer one.
    return re.compile(rf"(?<![{_DEVANAGARI}]){re.escape(word)}(?![{_DEVANAGARI}])")


def find_hindi_banned_words(text: str) -> list[str]:
    """Devanagari fear words present in `text`.

    Returns the words found, in list order, excluding technical terms and excluding
    words whose clause negates them.
    """
    scanned = _mask_technical_terms(text)
    found = []
    for word in HINDI_BANNED_WORDS:
        if _whole_word(word).search(scanned):
            found.append(word)
    for word in HINDI_BANNED_UNLESS_NEGATED:
        for match in _whole_word(word).finditer(scanned):
            clause = scanned[match.end():match.end() + _NEGATION_WINDOW]
            if not _NEGATION.search(clause):
                found.append(word)
                break
    return found


def find_fear_language(text: str) -> list[str]:
    """Every fear word in `text`, whichever language it is written in."""
    return find_banned_words(text) + find_hindi_banned_words(text)
