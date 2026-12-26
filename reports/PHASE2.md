# Phase 2: Data

**Result: 12,025 first-time tech startup filers from 2016 to 2023. 3,551 of them
(29.5%) raised again within 24 months.**

Source: 60 quarterly files, 2011 Q1 to 2025 Q4, from the SEC's
[Form D Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-d-data-sets)
(679,908 filings). Numbers come from [phase2_output.txt](phase2_output.txt),
[phase2_checks.txt](phase2_checks.txt) and [phase2_recount.txt](phase2_recount.txt).
The dataset is `data/first_time_filers.csv`: one row per company, with a link to
its SEC filing.

## The rules

**First-time filer:** a tech startup with no earlier Form D or amendment since
2011, in any industry, also as a co-issuer. It had raised more than $0.

**Raised again:** the company later filed a new notice that meets all of these:
- filed within 24 months of the first notice
- not an amendment and not a merger
- more than $0 sold
- its first sale came after the first notice was filed

## From filings to first-time filers

| Step | Left |
|---|---:|
| Tech startup notices, 2016 to 2023 | 23,236 |
| One per company | 15,197 |
| First-ever Form D filing | 13,253 |
| Had raised more than $0 | 12,135 |
| Not an investment vehicle | 12,094 |
| Not already registered with the SEC | **12,025** |

The last step was added during this phase. It removes 69 companies such as Spire
Global and SoundHound, which are listed on a stock market but looked young. The
raised-again rate stayed at 29.5%.

## Raised again, by year of first notice

| Year | First-time filers | Raised again | Rate |
|---|---:|---:|---:|
| 2016 | 1,479 | 485 | 32.8% |
| 2017 | 1,411 | 466 | 33.0% |
| 2018 | 1,578 | 471 | 29.8% |
| 2019 | 1,421 | 444 | 31.2% |
| 2020 | 1,348 | 499 | 37.0% |
| 2021 | 1,727 | 520 | 30.1% |
| 2022 | 1,691 | 374 | 22.1% |
| 2023 | 1,370 | 292 | 21.3% |
| **Total** | **12,025** | **3,551** | **29.5%** |

**The drop in 2022 and 2023 is in the filings, not caused by missing files.**
Fewer companies raised within 6 or 12 months too, and no quarter is missing. The
data doesn't say why. It matters for Phase 3: a model trained on the older years
will probably expect too many companies to raise again in the newer ones.

## How the answers were checked

- A second script that shares no code with the first recounted all 12,025
  answers from the raw SEC files. None disagreed.
- 16 of 16 rule tests on made-up examples pass.
- Random real examples of "yes" and "no" were read through. They were compared
  with the SEC's data files, not with the filings on the SEC website.

If we had counted differently:

| Way of counting | Rate |
|---|---:|
| Any later filing, amendments included (wrong) | 40.2% |
| Any later new notice | 32.9% |
| **Our rule** | **29.5%** |
| Stricter: sale at least 90 days after the first notice | 28.0% |

## Limits

- **Raising again is not the same as success.**
- **Some startups never file Form D.** They are missing, and a later raise with no
  filing counts as "no".
- **"No" means "not within 24 months".** 1,352 of the "no" companies (16%) filed a
  new notice after the 24 months.
- **Some "yes" answers may be the same funding round** reported in two parts. The
  stricter count suggests this is a small share.
- **A company that changes SEC number can be missed.** Matching names suggest up to
  59 may not be first-time filers and up to 12 later raises were missed.
- **A few amounts are extreme.** One form reports $2.6 billion. They are kept as
  filed, and Phase 3 must stop them from distorting the models.

## For Phase 3

- The columns `RAISED_AGAIN` and `NEXT_...` describe the future. Models must never
  use the `NEXT_...` columns.
- Suggested split: train on 2016 to 2019, test on 2022 and 2023. The 24-month
  answers for the training years were all known by the end of 2021, before the
  test starts. (Phase 3 chose its settings inside 2016 to 2019. The 2020 answers
  weren't all known before the test starts.)
