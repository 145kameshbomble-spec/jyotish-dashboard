"""Which houses and karakas each kind of life event is classically timed from.

These house/karaka attributions are standard Parashari significations rather than a
specific cited verse, so the rectification result carries source_status "needs_review"
like the rest of the rule material.
"""
from __future__ import annotations

EVENT_TYPES = {
    "marriage": {
        "houses": [7, 2, 11], "karakas": ["Venus", "Jupiter"], "varga": "D9",
        "label_en": "Marriage", "label_hi": "विवाह",
    },
    "first_job": {
        "houses": [10, 6, 2], "karakas": ["Sun", "Saturn", "Mercury"], "varga": "D10",
        "label_en": "First job / career start", "label_hi": "पहली नौकरी / करियर आरंभ",
    },
    "career_change": {
        "houses": [10, 6, 11], "karakas": ["Sun", "Saturn"], "varga": "D10",
        "label_en": "Career change", "label_hi": "करियर परिवर्तन",
    },
    "childbirth": {
        "houses": [5, 9, 2], "karakas": ["Jupiter"], "varga": "D7",
        "label_en": "Birth of a child", "label_hi": "संतान जन्म",
    },
    "parent_passing": {
        "houses": [9, 4, 8], "karakas": ["Sun", "Moon"], "varga": "D1",
        "label_en": "Passing of a parent", "label_hi": "माता-पिता का निधन",
    },
    "relocation": {
        "houses": [4, 12, 3], "karakas": ["Moon", "Mars"], "varga": "D4",
        "label_en": "Relocation", "label_hi": "स्थान परिवर्तन",
    },
    "major_illness": {
        "houses": [6, 8, 1], "karakas": ["Sun", "Mars", "Saturn"], "varga": "D1",
        "label_en": "Major health event", "label_hi": "बड़ी स्वास्थ्य घटना",
    },
    "education_milestone": {
        "houses": [4, 5, 9], "karakas": ["Mercury", "Jupiter"], "varga": "D4",
        "label_en": "Education milestone", "label_hi": "शिक्षा संबंधी उपलब्धि",
    },
    "property_purchase": {
        "houses": [4, 2, 11], "karakas": ["Mars", "Venus"], "varga": "D4",
        "label_en": "Property purchase", "label_hi": "संपत्ति क्रय",
    },
}
