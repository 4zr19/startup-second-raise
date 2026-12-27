# Phase 9: Quick second filings (added later)

**Question:** some startups counted as "raised again" filed the second time within weeks. Could
those be part of the same round, and do they change the results?

**Answer: the main finding doesn't change.** Few second filings were that quick. Ignoring them,
28.8% of the model's top picks still raised again, against 20.6% of all test startups.

This check was added after the first results were known. The models weren't retrained. The pass
rule was written into the script before it ran. Numbers come from
[phase9_quick_second_filings.txt](phase9_quick_second_filings.txt).

## How many were quick?

| First filed | Raised again | Within 30 days | Within 60 days | Within 90 days |
|---|---:|---:|---:|---:|
| 2016-2023, all | 3,551 | 70 (2.0%) | 151 (4.3%) | 252 (7.1%) |
| 2022-2023, the test group | 666 | 15 (2.3%) | 29 (4.4%) | 48 (7.2%) |
| 2024, January to September | 211 | 5 (2.4%) | 14 (6.6%) | 21 (10.0%) |

Days run from the first filing to the next separate one. Of the 48 in the test group, 14 also
filed again after day 90, so they still count in Method 2.

## Main results, 2022-2023 test group

| | Original | Method 1 (less fair) | Method 2 (main check) |
|---|---|---|---|
| Startups | 3,061 | 3,013 | 3,061 |
| All that raised again | 21.8% (20.3 to 23.3) | 20.5% (19.1 to 22.0) | 20.6% (19.3 to 22.1) |
| Simple rule, top 10% | 22.2% (17.9 to 27.2) | 21.3% (17.0 to 26.2) | 21.6% (17.3 to 26.5) |
| Model, top 10% | 29.4% (24.6 to 34.7) | 28.2% (23.5 to 33.6) | 28.8% (24.0 to 34.1) |
| Simple rule, ranking score | 0.531 (0.507 to 0.555) | 0.538 (0.514 to 0.561) | 0.537 (0.514 to 0.561) |
| Model, ranking score | 0.578 (0.555 to 0.602) | 0.589 (0.566 to 0.613) | 0.589 (0.566 to 0.614) |
| Model's lead, ranking score | +0.047 (+0.026 to +0.068) | +0.051 (+0.029 to +0.073) | +0.052 (+0.031 to +0.072) |

Brackets are 95% ranges. "Model" is the basic model.

- **Method 1** leaves out the 48 startups. It's less fair, because it removes only startups that
  raised again.
- **Method 2** keeps every startup but ignores any second filing within 90 days. A startup counts
  only if it filed again after day 90 and within 24 months.

The 2024 result doesn't change either: the model's lead was +0.012 (-0.029 to +0.054), which
could still be luck. Among small raises, the top 10 per quarter goes from 37 of 80 to 35 of 80
for 2022-2023, and stays at 5 of 30 for 2024.

## Example: Quick Custom Intelligence, Inc.

| | [First filing](https://www.sec.gov/Archives/edgar/data/2144112/000214411226000001/xslFormDX01/primary_doc.xml) | [Second filing](https://www.sec.gov/Archives/edgar/data/2144112/000214411226000002/xslFormDX01/primary_doc.xml) |
|---|---|---|
| Filed | July 14, 2026 | August 11, 2026 (28 days later) |
| Type | New notice | New notice, not an amendment |
| First sale | July 1, 2026 | July 30, 2026 |
| Security | Equity, and option or warrant | Equity only |
| Offering amount | $1,733,438, all sold | $13,382,776, all sold |
| Investors | 13 | 1 |

On paper these are two offerings. Whether they were one deal done in two steps can't be settled
from the forms. Method 2 doesn't count this second filing.

## Limits

- A quick second filing isn't proof of one round, and a slow one isn't proof of two.
- 90 days is a judgment call. Phase 4 ran a similar check using sale dates, with the same outcome.
- The models learned from the original answers, which include the quick filings.
