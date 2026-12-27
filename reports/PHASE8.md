# Phase 8: Four extra checks (added later)

**These checks were added after the main results were known. No model was retuned.**

- **Later startups raised less, not just later,** at least within 36 months.
- **The main results now have 95% ranges.** The 29.4% could reasonably be 24.6% to 34.7%.
- **The reading list moves to first raises under $2 million.** The test passed, but on 2024
  startups it passed by almost nothing (+0.001).
- **US venture funding peaked in 2021 and fell in 2022 and 2023.** That is context, not a
  proven cause.

Numbers come from [phase8_windows.txt](phase8_windows.txt), [phase8_ranges.txt](phase8_ranges.txt),
[phase8_small.txt](phase8_small.txt) and [phase8_funding.txt](phase8_funding.txt). The rules
for checks 1 and 3 were written into the script before it was run.

## 1. Did later startups raise less, or just later?

This uses the 11,673 startups with a full 36 months of data. Both columns use the same startups.

| First filed | Startups | Within 24 months | Within 36 months | Added |
|---|---:|---|---|---:|
| 2016 | 1,479 | 32.8% (30.4 to 35.2) | 39.7% (37.2 to 42.2) | +6.9 |
| 2017 | 1,411 | 33.0% (30.6 to 35.5) | 38.8% (36.3 to 41.4) | +5.8 |
| 2018 | 1,578 | 29.8% (27.6 to 32.2) | 36.4% (34.0 to 38.8) | +6.5 |
| 2019 | 1,421 | 31.2% (28.9 to 33.7) | 38.7% (36.2 to 41.3) | +7.5 |
| 2020 | 1,348 | 37.0% (34.5 to 39.6) | 42.7% (40.1 to 45.4) | +5.7 |
| 2021 | 1,727 | 30.1% (28.0 to 32.3) | 35.6% (33.3 to 37.8) | +5.4 |
| 2022 | 1,691 | 22.1% (20.2 to 24.2) | 28.4% (26.3 to 30.6) | +6.3 |
| 2023, January to September | 1,018 | 21.6% (19.2 to 24.2) | 28.5% (25.8 to 31.3) | +6.9 |

If later startups were only slower, they would catch up in the third year. They didn't.
They trailed 2016-2019 filers by 9.8 points at 24 months and 9.9 points at 36 months
(range 7.8 to 12.2).

They could still raise after 36 months, or raise without filing a Form D.

## 2. 95% ranges

Each result comes from a limited number of startups, so some of it is luck. The underlying
value could reasonably be anywhere in its range.

| Result, 2022-2023 test | Value | 95% range |
|---|---:|---|
| All startups that raised again | 21.8% | 20.3% to 23.3% |
| Basic model's top 10%, 90 of 306 | 29.4% | 24.6% to 34.7% |
| Stronger model's top 10%, 90 of 306 | 29.4% | 24.6% to 34.7% |
| Simple rule's top 10%, about 68 of 306 | 22.2% | 17.9% to 27.2% |
| Basic model's top 10 per quarter, 22 of 80 | 27.5% | 18.9% to 38.1% |
| Simple rule's ranking score | 0.531 | 0.507 to 0.555 |
| Basic model's ranking score | 0.578 | 0.555 to 0.602 |
| Stronger model's ranking score | 0.583 | 0.557 to 0.607 |
| Basic model's lead in ranking score | +0.047 | +0.026 to +0.068 |
| Basic model's lead in the top 10% | +7.2 points | +2.2 to +11.1 |

The 22 of 80 result can't be told apart from the 21.8% average, because its range includes it.

## 3. First raises under $2 million

| Basic model against the simple rule | 2022-2023 | 2024, January to September |
|---|---|---|
| Startups under $2M | 1,562 | 490 |
| All of them that raised again | 21.9% | 20.8% |
| Ranking score, rule and model | 0.552 and 0.635 | 0.536 and 0.538 |
| Model's lead | **+0.083** (+0.044 to +0.119) | **+0.001** (-0.069 to +0.070) |
| Top 10% that raised again, rule and model | 25.4% and 39.7% | 16.9% and 16.3% |
| Model's top 10 per quarter | 37 of 80 (35.7% to 57.1%) | 5 of 30 (7.3% to 33.6%) |

**By the rule set in advance, the model passes and the list changes.** It needed a clear lead
on 2022-2023 and any lead on 2024.

**But the 2024 pass means very little.** A lead of +0.001 is a tie, and the model's top picks
that year raised again no more often than average. The 2022-2023 result also flatters the
model, because Phase 4 had already shown it did well on smaller raises in those years.

**Why change the list anyway?** For $2 million or more, the model had no clear lead in either
period (+0.026, range -0.005 to +0.055, and +0.024, range -0.036 to +0.082). Under $2 million it
has at least one clear result. That is a better reason, not a strong one.

### The new reading list

Top 10 of the 369 first-time filers under $2 million, July to September 2026:

| Rank | Company | State | Raised so far | Investors | Old rank, of all 515 |
|---:|---|---|---:|---:|---:|
| 1 | Sibel Technologies Inc. | Delaware | $1,000,000 | 17 | 23 |
| 2 | Universal Graphene Products, Inc. | Oregon | $800,000 | 12 | 24 |
| 3 | Vigilis, Inc. | Washington | $1,200,000 | 9 | 34 |
| 4 | Parle Systems, Inc. | Virginia | $550,000 | 7 | 40 |
| 5 | Blackout Technologies, Inc. | New York | $300,000 | 1 | 43 |
| 6 | Analytical Insider Inc | Colorado | $165,000 | 6 | 45 |
| 7 | RevenueLens.ai Inc. | Delaware | $640,000 | 11 | 53 |
| 8 | Quick Custom Intelligence, Inc. | California | $1,733,438 | 13 | 60 |
| 9 | EAI Holdings, Inc. | Colorado | $400,000 | 3 | 62 |
| 10 | Grex Defense, Inc. | Colorado | $525,000 | 8 | 63 |

- The model scores and their order are unchanged. Larger raises were only filtered out.
- The scores are close: 10th place scored 0.413 and 11th scored 0.411.
- The fact sheets and website still show the old ten. They will be updated in Part 2, after
  each new filing is checked on sec.gov.

## 4. Venture funding, for context

US venture deal totals from the
[NVCA 2025 Yearbook](https://nvca.org/wp-content/uploads/2025/03/2025-NVCA-Yearbook.pdf),
page 12, with data provided by PitchBook:

| Year | Invested | Deals | Our raise-again rate, 24 months, by first-filing year |
|---|---:|---:|---:|
| 2016 | $83.8 billion | 11,223 | 32.8% |
| 2017 | $91.0 billion | 12,035 | 33.0% |
| 2018 | $146.7 billion | 12,772 | 29.8% |
| 2019 | $153.8 billion | 13,842 | 31.2% |
| 2020 | $175.0 billion | 14,002 | 37.0% |
| 2021 | $356.3 billion | 19,427 | 30.1% |
| 2022 | $233.2 billion | 18,092 | 22.1% |
| 2023 | $165.1 billion | 14,765 | 21.6% (January to September) |
| 2024 | $215.4 billion | 14,320 | not measured here |

**We don't claim that funding caused the drop.** The two don't line up neatly: more was
invested in 2022 than in 2016 to 2020, yet 2022 filers raised again less often. These totals
also cover every stage, including very large deals far bigger than most first raises here.
NVCA revises its figures, so other editions show slightly different totals.

## How it was checked

- The 24- and 36-month answers were recounted from 43 raw SEC files with separate code: 0
  of 11,673 disagreed.
- The basic model gives exactly the same scores as in Phase 3, which shows it wasn't retuned.
- All nine years of funding figures were compared with the table in the PDF.
- `tests/test_phase8.py`: 8 of 8 checks pass.

As before, raising again is not the same as success, and some startups never file.
