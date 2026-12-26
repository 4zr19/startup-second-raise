# Phase 3: Model

**Result: both models ranked startups better than the simple rule on 2022-2023
filings, but the edge is small. The stronger model did no better than the basic one.**

Numbers come from [phase3_choose.txt](phase3_choose.txt) and
[phase3_test.txt](phase3_test.txt). The data is the Phase 2 dataset, built from the SEC's
[Form D Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-d-data-sets).

## How the test worked

| | Years | Startups | Raised again |
|---|---|---:|---:|
| Learn from | 2016-2019 | 5,889 | 31.7% |
| Test on | 2022-2023 | 3,061 | 21.8% |

- 2020 and 2021 are left out on purpose. On 1 January 2022, their full 24-month
  answers weren't known yet, so using them would have been peeking.
- The simple rule and all model settings were chosen using 2016-2019 only. They
  were locked before the test, and were not changed afterwards.
- The models see 22 inputs, all from the first form. They never see company names,
  people, or anything filed later.

## What was compared

1. **Simple rule:** look up one fact. Of the 22 facts, the number of investors
   ranked startups best in 2016-2019.
2. **Basic model:** logistic regression, which adds up points for each fact.
3. **Stronger model:** boosted decision trees, which can learn combinations of facts.

The simple rule, learned from 2016-2019:

| Investors on the first form | Raised again |
|---|---:|
| 0 or 1 | 23.4% |
| 2 or 3 | 28.1% |
| 4 to 7 | 34.3% |
| 8 to 13 | 36.6% |
| 14 or more | 38.0% |

## Results on 2022-2023

| | Ranking score | Raised again, among its top 10% | Error (lower is better) |
|---|---:|---:|---:|
| Guessing | 0.500 | 21.8% | 0.180 |
| Simple rule | 0.531 | 22.2% | 0.182 |
| Basic model | 0.578 | 29.4% | 0.184 |
| Stronger model | 0.583 | 29.4% | 0.182 |

- **Ranking score** (AUC): take one startup that raised again and one that didn't.
  How often does the method score the right one higher? 0.5 is a coin flip and 1.0 is perfect.
- **Top 10%** is 306 startups. Each model's list had 90 that raised again, against
  about 67 expected from guessing and 68 from the simple rule.
- **Error** (Brier score) measures how far the predicted percentages were from
  what happened.

## Could the gaps be luck?

The test was repeated on 1,000 random re-draws of the test companies.

| Ranking score gap | Gap | Likely range |
|---|---:|---:|
| Simple rule over guessing | +0.031 | +0.007 to +0.054 |
| Basic model over simple rule | +0.047 | +0.027 to +0.067 |
| Stronger model over simple rule | +0.052 | +0.030 to +0.074 |
| Stronger model over basic model | +0.005 | -0.008 to +0.018 |

The gaps over the simple rule are unlikely to be luck. The gap between the two
models could be. This covers luck in which companies were tested, not how
different future years might be.

## Problems to know about

- **The predicted percentages are too high.** The models expected about 33% to raise
  again, and 21.8% did. On error, neither model beat guessing. Use the scores to
  put startups in order, not as real chances.
- **Even the best list is mostly "no".** About 7 in 10 of the models' top 10% did not
  raise again within 24 months.
- **The simple rule got weaker.** It scored 0.575 on 2018-2019 and 0.531 on 2022-2023.
  The models also slipped, from about 0.63 to 0.58.
- **Raising again is not the same as success,** and some startups never file.

## Checks

- 9 of 9 tests pass, including: changing every future column leaves the inputs
  identical, and no company is in both groups.
- With the 2016-2019 answers shuffled, the stronger model scored 0.479, about the
  same as guessing. A high score there would have meant it was cheating.
- The ranking scores and the models' top-10% counts were recalculated a second way
  and matched.

## Left for Phase 4

Which facts matter most, whether the result holds in each year and for different
kinds of startup, and the final verdict.
