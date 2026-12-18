# Rule Base

Every yoga and dosha the engine evaluates (`backend/rules/data_yogas.json`, `data_doshas.json`), generated from the rule data so this list cannot drift out of sync with the code. Per `PRINCIPLES.md`, no rule here cites a specific chapter or verse unless it has actually been checked against a source text - `needs_review` means exactly that: the definition is standard/well-known in the modern Jyotish tradition, but has not yet been matched to a specific classical citation.

## Yogas

| id | life areas | confidence | source | source_status |
|---|---|---|---|---|
| `ruchaka_yoga` | career | medium | Brihat Parashara Hora Shastra (Pancha Mahapurusha Yoga) | needs_review |
| `bhadra_yoga` | education, career | medium | Brihat Parashara Hora Shastra (Pancha Mahapurusha Yoga) | needs_review |
| `hamsa_yoga` | spirituality, career | medium | Brihat Parashara Hora Shastra (Pancha Mahapurusha Yoga) | needs_review |
| `malavya_yoga` | marriage | medium | Brihat Parashara Hora Shastra (Pancha Mahapurusha Yoga) | needs_review |
| `sasha_yoga` | career | medium | Brihat Parashara Hora Shastra (Pancha Mahapurusha Yoga) | needs_review |
| `gajakesari_yoga` | career, education | medium | Classical Parashari tradition | needs_review |
| `budhaditya_yoga` | education, career | medium | Classical Parashari tradition | needs_review |
| `chandra_mangala_yoga` | wealth | medium | Classical Parashari tradition | needs_review |
| `adhi_yoga` | career, wealth | low | Classical Parashari tradition | needs_review |
| `sunapha_yoga` | wealth | low | Classical Parashari tradition | needs_review |
| `anapha_yoga` | spirituality | low | Classical Parashari tradition | needs_review |
| `durudhara_yoga` | wealth | low | Classical Parashari tradition | needs_review |
| `neecha_bhanga_raja_yoga_mars` | career | low | Classical Parashari tradition (Neecha Bhanga) | needs_review |
| `raja_yoga_9_10` | career | medium | Classical Parashari tradition (kendra-trikona Raja Yoga) | needs_review |
| `raja_yoga_1_9` | career | medium | Classical Parashari tradition (kendra-trikona Raja Yoga) | needs_review |
| `raja_yoga_1_5` | career, education | medium | Classical Parashari tradition (kendra-trikona Raja Yoga) | needs_review |
| `raja_yoga_5_9` | career, spirituality | medium | Classical Parashari tradition (kendra-trikona Raja Yoga) | needs_review |
| `dhana_yoga_2_11` | wealth | medium | Classical Parashari tradition (Dhana Yoga) | needs_review |
| `parivartana_1_10` | career | medium | Classical Parashari tradition (Parivartana Yoga) | needs_review |
| `parivartana_2_11` | wealth | medium | Classical Parashari tradition (Parivartana Yoga) | needs_review |
| `daridra_yoga_11th_lord` | wealth | low | Classical Parashari tradition (Daridra Yoga) | needs_review |
| `daridra_yoga_2nd_lord` | wealth | low | Classical Parashari tradition (Daridra Yoga) | needs_review |
| `viparita_raja_yoga` | career | low | Classical Parashari tradition (Viparita Raja Yoga) | needs_review |

## Doshas

| id | life areas | confidence | source | source_status |
|---|---|---|---|---|
| `manglik_dosha` | marriage | low | Classical tradition (Mangal Dosha); cancellation list simplified | needs_review |
| `kaal_sarp_dosha` | - | low | Popular Jyotish tradition (Kaal Sarp Yoga); not found explicitly in the oldest classical texts | needs_review |
| `partial_kaal_sarp_dosha` | - | low | Popular Jyotish tradition (Kaal Sarp Yoga, partial) | needs_review |
| `pitra_dosha` | family | low | Popular Jyotish tradition (Pitra Dosha) | needs_review |
| `guru_chandal_dosha` | spirituality | low | Popular Jyotish tradition (Guru Chandal Dosha) | needs_review |
| `grahan_dosha` | - | low | Popular Jyotish tradition (Grahan Dosha) | needs_review |
| `kemadruma_dosha` | - | low | Classical Parashari tradition (Kemadruma Yoga); cancellation list simplified | needs_review |

## Needs review

All 30 of 30 rules are currently `needs_review` - every one of them needs a manual check against a printed classical text (BPHS, Phaladeepika, Saravali, etc.) before `source_status` can be upgraded to `verified`. None of them has an invented chapter/verse number; `source.chapter` and `source.verse` are left `null` until a real citation is found.

Readings (planet-in-house, house-lord-in-house, lagna-by-sign, Moon-nakshatra) are template-generated from general classical significations (`backend/rules/readings.py`) rather than individually authored per combination, and are likewise all `needs_review`.
