# Expert Review Log

Where disagreements from reviewing jyotishis get recorded, and what was changed in
response. This file is the audit trail for `source_status` moving from `needs_review`
to `verified` - nothing should be marked verified without a row here saying who checked
it and against which text.

## How a review round works

1. Generate the sample set (30 anonymised readings, no names or places):

   ```powershell
   python -m backend.scripts.export_review_samples review_samples 30
   ```

   Samples are synthetic birth moments spread across eras, hemispheres, time zones and
   lagnas, including the awkward cases (pre-1955 India, DST abroad, near-midnight,
   high latitude). They are gitignored - they are produced for reviewers, not committed.

2. Send `review_samples/` to 2-3 experienced jyotishis along with `docs/RULES.md`
   (every rule and its current `source_status`) and `docs/METHODS.md` (how each number
   is produced, including the known simplifications).

3. Each sample carries `reviewer_prompts` - the specific questions worth answering:
   calculation accuracy, whether cancellations were applied correctly, whether any
   wording overstates what the chart supports, whether remedies are appropriate, and
   which `needs_review` sources they can confirm.

4. Record every disagreement below, then make the change and link it.

## Open questions flagged by the build itself

These are known gaps the team already knows about; reviewers should not have to find
them. They are listed here so a reviewer's time goes on what we *cannot* see.

| # | Area | What needs an expert eye | Status |
|---|---|---|---|
| 1 | Shadbala | The six components are provisional placeholders, not the full BPHS sub-component maths. The absolute scale does not line up with the classical required-minimum rupas, which is why life-area strength is ranked *relatively* within a chart. Needs recalibration against Jagannatha Hora. | Open |
| 2 | Vedha (transits) | The favourable-house gochar table is solid; the Vedha obstruction pairs are far less standardised across texts and this implementation should be treated as illustrative until confirmed. | Open - priority |
| 3 | Ashtakoota: Vashya and Yoni | Both are classically graded through a full compatibility matrix. Here, identical groups score full marks, known antagonistic pairs score zero, everything else takes the neutral middle. Needs the real matrices. | Open |
| 4 | All 64 yoga/dosha rules | Every rule is `needs_review`: definitions are standard and well known, but none has been matched to a specific chapter and verse. No chapter/verse number has been invented - those fields stay `null`. | Open |
| 5 | Template readings | Planet-in-house (108), house-lord-in-house (144), lagna-by-sign (12) and Moon-nakshatra (27) are generated from lookup tables rather than individually authored. Reviewers should say where a generated line is too generic to be useful or too strong to be fair. | Open |
| 6 | Numerology compound numbers | Readings for 10-52 are deliberately empty rather than invented; they need transcribing from Cheiro's Book of Numbers. | Open |
| 7 | Jagannatha Hora reference values | `backend/tests/reference_charts.json` still has `TODO` expected values for 15 charts; the accuracy test skips until they are filled. | Open |

## Disagreements and changes

Add one row per point raised. Keep the reviewer's wording in "Reviewer's point" rather
than paraphrasing it into agreement.

| Date | Reviewer | Sample / rule id | Reviewer's point | Decision | Change made |
|---|---|---|---|---|---|
| _(none yet - first review round not run)_ | | | | | |

### Decision vocabulary

- **Accepted** - rule or wording changed; link the commit.
- **Accepted with scope** - changed, but narrower than suggested; say why.
- **Noted, not changed** - a genuine difference of school or tradition. Record both
  positions; do not quietly pick one. If two reviewers disagree with each other, that
  belongs here too.
- **Deferred** - agreed, but needs work beyond this round (e.g. Shadbala recalibration).

## Promoting a rule to `verified`

A rule's `source_status` may become `verified` only when a reviewer has confirmed the
definition against a named printed text **and** given the chapter/verse, which then goes
into the rule's `source` block. Until then it stays `needs_review` and
`source.chapter` / `source.verse` stay `null` - see `docs/PRINCIPLES.md`, "Never invent
sources".
