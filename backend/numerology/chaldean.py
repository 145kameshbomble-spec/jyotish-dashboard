"""Chaldean numerology: name number, birth number, destiny number.

This is NOT Jyotish. It is a separate system with its own history and its own
assumptions, and the API/UI label it that way wherever it appears.

The letter values below are the standard Chaldean table (note the absence of 9, which
the system treats as sacred and never assigns to a letter) - that part is deterministic
and checkable. The *meanings* are a different matter: Cheiro's Book of Numbers gives
specific readings for each compound number 10-52, and those are not reproduced from
memory here. Per the "never invent sources" principle, single-digit meanings are given
in deliberately general terms, and compound-number meanings are left empty with
`source_status: "needs_review"` for someone to fill in from the source text - the same
pattern as the Jagannatha Hora reference values in backend/tests/reference_charts.json.
"""
from __future__ import annotations

from datetime import date

# Standard Chaldean letter values. 9 is deliberately unassigned in this system.
CHALDEAN_VALUES = {
    "A": 1, "I": 1, "J": 1, "Q": 1, "Y": 1,
    "B": 2, "K": 2, "R": 2,
    "C": 3, "G": 3, "L": 3, "S": 3,
    "D": 4, "M": 4, "T": 4,
    "E": 5, "H": 5, "N": 5, "X": 5,
    "U": 6, "V": 6, "W": 6,
    "O": 7, "Z": 7,
    "F": 8, "P": 8,
}

SINGLE_DIGIT_MEANINGS_EN = {
    1: "Associated with initiative, independence, and a wish to lead or originate.",
    2: "Associated with sensitivity, cooperation, and working alongside others.",
    3: "Associated with expression, creativity, and a wide-ranging mind.",
    4: "Associated with structure, method, and a practical, steady approach.",
    5: "Associated with versatility, movement, and quick adaptation.",
    6: "Associated with responsibility, care for others, and an eye for harmony.",
    7: "Associated with reflection, study, and a preference for depth over breadth.",
    8: "Associated with organisation, endurance, and long-horizon effort.",
    9: "Associated with drive, conviction, and wide concerns beyond the self.",
}
SINGLE_DIGIT_MEANINGS_HI = {
    1: "पहल, स्वतंत्रता और नेतृत्व या नवसृजन की इच्छा से जुड़ा।",
    2: "संवेदनशीलता, सहयोग और दूसरों के साथ मिलकर कार्य करने से जुड़ा।",
    3: "अभिव्यक्ति, रचनात्मकता और विस्तृत सोच से जुड़ा।",
    4: "संरचना, व्यवस्था और व्यावहारिक, स्थिर दृष्टिकोण से जुड़ा।",
    5: "बहुमुखता, गतिशीलता और शीघ्र अनुकूलन से जुड़ा।",
    6: "उत्तरदायित्व, दूसरों की देखभाल और सामंजस्य की दृष्टि से जुड़ा।",
    7: "चिंतन, अध्ययन और गहराई को विस्तार पर वरीयता देने से जुड़ा।",
    8: "संगठन, सहनशक्ति और दीर्घकालिक प्रयास से जुड़ा।",
    9: "प्रेरणा, दृढ़ विश्वास और स्वयं से परे व्यापक सरोकारों से जुड़ा।",
}

# Compound numbers 10-52. Cheiro assigns a distinct reading to each; those readings are
# not reproduced from memory. Fill these in from the source text, then flip
# source_status to "verified" for the ones checked.
COMPOUND_MEANINGS: dict[int, dict] = {n: {"meaning_en": None, "meaning_hi": None} for n in range(10, 53)}

SOURCE = {"text": "Chaldean numerology; compound-number readings per Cheiro's Book of Numbers (not yet transcribed)", "chapter": None, "verse": None}


def _reduce_to_single(number: int) -> int:
    while number > 9:
        number = sum(int(digit) for digit in str(number))
    return number


def _compound_and_single(total: int) -> dict:
    """Chaldean practice keeps the compound total (the 'double number') alongside the
    reduced single digit, because the two are read together."""
    single = _reduce_to_single(total)
    compound = total if 10 <= total <= 52 else None
    return {
        "total": total,
        "compound_number": compound,
        "single_digit": single,
        "compound_meaning_en": COMPOUND_MEANINGS.get(compound, {}).get("meaning_en") if compound else None,
        "compound_meaning_hi": COMPOUND_MEANINGS.get(compound, {}).get("meaning_hi") if compound else None,
        "single_digit_meaning_en": SINGLE_DIGIT_MEANINGS_EN[single],
        "single_digit_meaning_hi": SINGLE_DIGIT_MEANINGS_HI[single],
    }


def name_number(name: str) -> dict:
    """Sum of the Chaldean values of the letters in the name. Non-letters are ignored."""
    letters = [ch for ch in name.upper() if ch in CHALDEAN_VALUES]
    total = sum(CHALDEAN_VALUES[ch] for ch in letters)
    result = _compound_and_single(total) if total else {
        "total": 0, "compound_number": None, "single_digit": None,
        "compound_meaning_en": None, "compound_meaning_hi": None,
        "single_digit_meaning_en": None, "single_digit_meaning_hi": None,
    }
    result["letters_counted"] = len(letters)
    return result


def birth_number(birth_date: date) -> dict:
    """From the day of the month alone."""
    return _compound_and_single(birth_date.day)


def destiny_number(birth_date: date) -> dict:
    """From every digit of the full date of birth."""
    digits = f"{birth_date.year:04d}{birth_date.month:02d}{birth_date.day:02d}"
    return _compound_and_single(sum(int(d) for d in digits))


def report(name: str, birth_date: date) -> dict:
    return {
        "system": "chaldean_numerology",
        "is_jyotish": False,
        "note_en": "Numerology is a separate system from Vedic astrology. It is shown here as its own module and does not feed into any chart reading, forecast, or remedy.",
        "note_hi": "अंक ज्योतिष, वैदिक ज्योतिष से एक अलग प्रणाली है। इसे यहाँ एक स्वतंत्र मॉड्यूल के रूप में दिखाया गया है और यह किसी भी कुंडली-फल, पूर्वानुमान या उपाय को प्रभावित नहीं करता।",
        "name_number": name_number(name),
        "birth_number": birth_number(birth_date),
        "destiny_number": destiny_number(birth_date),
        "source": SOURCE,
        "source_status": "needs_review",
        "compound_meanings_filled": sum(1 for v in COMPOUND_MEANINGS.values() if v["meaning_en"]),
        "compound_meanings_total": len(COMPOUND_MEANINGS),
    }
