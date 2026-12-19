"""Tiered remedy catalogue per graha: free behavioural conduct, free mantra, low-cost
daan/fasting, and an optional gemstone (tier 4, issued only to strengthen a functional
benefic - never to a functional malefic, per the product principle).
"""
from __future__ import annotations

CATALOGUE = {
    "Sun": {
        "behavioural_en": "Offer respect to father figures and those in authority; rise with the sun when possible; practice Surya Namaskar at sunrise.",
        "behavioural_hi": "पिता-तुल्य और अधिकारी व्यक्तियों का सम्मान करें; संभव हो तो सूर्योदय के साथ उठें; सूर्योदय पर सूर्य नमस्कार करें।",
        "mantra": {"devanagari": "ॐ सूर्याय नमः", "transliteration": "Om Suryaya Namaha", "meaning_en": "Salutations to the Sun.", "meaning_hi": "सूर्य को नमन।", "count": 108, "day_en": "Sunday", "day_hi": "रविवार"},
        "daan_en": "Wheat, jaggery, or copper, given on a Sunday.", "daan_hi": "रविवार को गेहूं, गुड़ या तांबा दान करें।",
        "fasting_en": "A simple Sunday fast (one meal, before sunset) is a traditional option.", "fasting_hi": "रविवार को एक सामान्य उपवास (सूर्यास्त से पहले एक बार भोजन) एक पारंपरिक विकल्प है।",
        "gemstone_en": "Ruby", "gemstone_hi": "माणिक्य",
    },
    "Moon": {
        "behavioural_en": "Be gentle with your mother and with your own emotional needs; keep a steady sleep routine; spend quiet time near water.",
        "behavioural_hi": "अपनी माता और अपनी भावनात्मक आवश्यकताओं के प्रति सौम्य रहें; नियमित नींद की दिनचर्या रखें; जल के निकट शांत समय बिताएं।",
        "mantra": {"devanagari": "ॐ सोमाय नमः", "transliteration": "Om Somaya Namaha", "meaning_en": "Salutations to the Moon.", "meaning_hi": "चंद्रमा को नमन।", "count": 108, "day_en": "Monday", "day_hi": "सोमवार"},
        "daan_en": "Rice, silver, or white clothes, given on a Monday.", "daan_hi": "सोमवार को चावल, चांदी या सफेद वस्त्र दान करें।",
        "fasting_en": "A simple Monday fast is a traditional option.", "fasting_hi": "सोमवार को एक सामान्य उपवास एक पारंपरिक विकल्प है।",
        "gemstone_en": "Pearl", "gemstone_hi": "मोती",
    },
    "Mars": {
        "behavioural_en": "Channel energy into physical activity or sport; practice patience before reacting; support siblings.",
        "behavioural_hi": "ऊर्जा को शारीरिक गतिविधि या खेल में लगाएं; प्रतिक्रिया देने से पहले धैर्य रखें; भाई-बहनों का सहयोग करें।",
        "mantra": {"devanagari": "ॐ भौमाय नमः", "transliteration": "Om Bhaumaya Namaha", "meaning_en": "Salutations to Mars.", "meaning_hi": "मंगल को नमन।", "count": 108, "day_en": "Tuesday", "day_hi": "मंगलवार"},
        "daan_en": "Red lentils (masoor), copper, or red cloth, given on a Tuesday.", "daan_hi": "मंगलवार को मसूर दाल, तांबा या लाल वस्त्र दान करें।",
        "fasting_en": "A simple Tuesday fast is a traditional option.", "fasting_hi": "मंगलवार को एक सामान्य उपवास एक पारंपरिक विकल्प है।",
        "gemstone_en": "Red Coral", "gemstone_hi": "मूंगा",
    },
    "Mercury": {
        "behavioural_en": "Practice clear, honest communication; read or write daily; keep commitments in business dealings.",
        "behavioural_hi": "स्पष्ट और ईमानदार संवाद का अभ्यास करें; प्रतिदिन पढ़ें या लिखें; व्यापारिक वचनों का पालन करें।",
        "mantra": {"devanagari": "ॐ बुधाय नमः", "transliteration": "Om Budhaya Namaha", "meaning_en": "Salutations to Mercury.", "meaning_hi": "बुध को नमन।", "count": 108, "day_en": "Wednesday", "day_hi": "बुधवार"},
        "daan_en": "Green moong dal or green cloth, given on a Wednesday.", "daan_hi": "बुधवार को हरी मूंग दाल या हरा वस्त्र दान करें।",
        "fasting_en": "A simple Wednesday fast is a traditional option.", "fasting_hi": "बुधवार को एक सामान्य उपवास एक पारंपरिक विकल्प है।",
        "gemstone_en": "Emerald", "gemstone_hi": "पन्ना",
    },
    "Jupiter": {
        "behavioural_en": "Study or teach something regularly; show respect to teachers and elders; keep ethical commitments.",
        "behavioural_hi": "नियमित रूप से अध्ययन या अध्यापन करें; गुरुजनों और बड़ों का सम्मान करें; नैतिक प्रतिबद्धताओं का पालन करें।",
        "mantra": {"devanagari": "ॐ गुरवे नमः", "transliteration": "Om Gurave Namaha", "meaning_en": "Salutations to Jupiter (Guru).", "meaning_hi": "गुरु (बृहस्पति) को नमन।", "count": 108, "day_en": "Thursday", "day_hi": "गुरुवार"},
        "daan_en": "Turmeric, chana dal, or yellow cloth, given on a Thursday.", "daan_hi": "गुरुवार को हल्दी, चना दाल या पीला वस्त्र दान करें।",
        "fasting_en": "A simple Thursday fast is a traditional option.", "fasting_hi": "गुरुवार को एक सामान्य उपवास एक पारंपरिक विकल्प है।",
        "gemstone_en": "Yellow Sapphire", "gemstone_hi": "पुखराज",
    },
    "Venus": {
        "behavioural_en": "Nurture your closest relationships with care; make space for creative or artistic expression; practice moderation in indulgence.",
        "behavioural_hi": "अपने घनिष्ठ संबंधों का सावधानीपूर्वक पोषण करें; रचनात्मक या कलात्मक अभिव्यक्ति के लिए समय निकालें; भोग-विलास में संयम रखें।",
        "mantra": {"devanagari": "ॐ शुक्राय नमः", "transliteration": "Om Shukraya Namaha", "meaning_en": "Salutations to Venus.", "meaning_hi": "शुक्र को नमन।", "count": 108, "day_en": "Friday", "day_hi": "शुक्रवार"},
        "daan_en": "Curd, white sweets, or silver, given on a Friday.", "daan_hi": "शुक्रवार को दही, सफेद मिठाई या चांदी दान करें।",
        "fasting_en": "A simple Friday fast is a traditional option.", "fasting_hi": "शुक्रवार को एक सामान्य उपवास एक पारंपरिक विकल्प है।",
        "gemstone_en": "Diamond or White Sapphire", "gemstone_hi": "हीरा या श्वेत पुखराज",
    },
    "Saturn": {
        "behavioural_en": "Keep commitments patiently even when progress feels slow; be fair and consistent with those who work for or with you; avoid cutting corners.",
        "behavioural_hi": "प्रगति धीमी लगने पर भी धैर्यपूर्वक प्रतिबद्धताएं निभाएं; अपने साथ काम करने वालों के प्रति निष्पक्ष और सुसंगत रहें; शॉर्टकट से बचें।",
        "mantra": {"devanagari": "ॐ शनैश्चराय नमः", "transliteration": "Om Shanaishcharaya Namaha", "meaning_en": "Salutations to Saturn.", "meaning_hi": "शनि को नमन।", "count": 108, "day_en": "Saturday", "day_hi": "शनिवार"},
        "daan_en": "Black sesame, iron, mustard oil, or black cloth, given on a Saturday.", "daan_hi": "शनिवार को काला तिल, लोहा, सरसों का तेल या काला वस्त्र दान करें।",
        "fasting_en": "A simple Saturday fast is a traditional option.", "fasting_hi": "शनिवार को एक सामान्य उपवास एक पारंपरिक विकल्प है।",
        "gemstone_en": "Blue Sapphire", "gemstone_hi": "नीलम",
    },
    "Rahu": {
        "behavioural_en": "Stay grounded when ambition rises quickly; avoid shortcuts in pursuit of status; question unconventional impulses before acting on them.",
        "behavioural_hi": "महत्वाकांक्षा तेजी से बढ़ने पर भी संतुलित रहें; प्रतिष्ठा की चाह में शॉर्टकट से बचें; अपरंपरागत आवेगों पर कार्य करने से पहले उन्हें परखें।",
        "mantra": {"devanagari": "ॐ राहवे नमः", "transliteration": "Om Rahave Namaha", "meaning_en": "Salutations to Rahu.", "meaning_hi": "राहु को नमन।", "count": 108, "day_en": "Saturday", "day_hi": "शनिवार"},
        "daan_en": "Mustard oil or a blanket, given on a Saturday.", "daan_hi": "शनिवार को सरसों का तेल या कंबल दान करें।",
        "fasting_en": "A simple Saturday fast is a traditional option.", "fasting_hi": "शनिवार को एक सामान्य उपवास एक पारंपरिक विकल्प है।",
        "gemstone_en": "Hessonite (Gomed)", "gemstone_hi": "गोमेद",
    },
    "Ketu": {
        "behavioural_en": "Make room for quiet reflection; avoid withdrawing from responsibilities entirely; channel detachment into focus rather than disengagement.",
        "behavioural_hi": "शांत चिंतन के लिए समय निकालें; उत्तरदायित्वों से पूरी तरह दूर न हों; वैराग्य को ध्यान केंद्रित करने में लगाएं, उदासीनता में नहीं।",
        "mantra": {"devanagari": "ॐ केतवे नमः", "transliteration": "Om Ketave Namaha", "meaning_en": "Salutations to Ketu.", "meaning_hi": "केतु को नमन।", "count": 108, "day_en": "Saturday", "day_hi": "शनिवार"},
        "daan_en": "A multicolour blanket or sesame, given on a Saturday.", "daan_hi": "शनिवार को बहुरंगी कंबल या तिल दान करें।",
        "fasting_en": "A simple Saturday fast is a traditional option.", "fasting_hi": "शनिवार को एक सामान्य उपवास एक पारंपरिक विकल्प है।",
        "gemstone_en": "Cat's Eye", "gemstone_hi": "लहसुनिया",
    },
}
