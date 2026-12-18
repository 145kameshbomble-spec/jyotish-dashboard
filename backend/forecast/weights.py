"""Single place to tune how the four monthly-scoring inputs combine, per the roadmap's
"make weights configurable in one file" instruction. See docs/METHODS.md for the
method this feeds into.
"""
from __future__ import annotations

WEIGHTS = {
    "natal_promise": 0.35,  # Phase 2 life-area strength_score - "you cannot get what the chart doesn't promise"
    "dasha": 0.25,          # current maha/antar lord's relation to the area's houses/karakas
    "transit": 0.30,        # gochar favourability + Ashtakavarga transit bindus + double transit
    "sade_sati": 0.10,      # universal dampening while Sade Sati/Dhaiya is active
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9, "forecast weights must sum to 1.0"

# Score -> label thresholds (score is roughly -2..+2 after weighting).
LABEL_THRESHOLDS = {"supportive": 0.6, "mixed_upper": 0.6, "mixed_lower": -0.6, "challenging": -0.6}

# Sade Sati / Dhaiya dampening applied to the "sade_sati" component, before weighting.
SADE_SATI_PHASE_PENALTY = {"phase_1_rising": -0.6, "phase_2_peak": -1.0, "phase_3_setting": -0.6}
DHAIYA_PENALTY = -0.5
