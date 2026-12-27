# Second Raise

**[See the live site](https://4zr19.github.io/startup-second-raise/)**

**Can a startup's first SEC filing tell you whether it will raise money again?**

When a US startup raises money privately, it usually files a short form with the SEC, called
Form D. This project tests which details in a tech startup's first Form D predict that it raises
again within 24 months. I built it with [Claude Code](https://claude.com/claude-code).

**Answer: the first filing holds a real clue, but a weak one.** Only 3 in 10 of the model's top
picks raised again, against about 2 in 10 of all the startups tested.

## Method

1. **Data.** From the SEC's public Form D files, I found 12,025 tech startups that filed for the
   first time from 2016 to 2023. Funds, real estate and investment vehicles are left out.
2. **Raised again** means a separate new Form D within 24 months, with money sold and a first sale
   after the first form was filed. Amendments and mergers don't count.
3. **Fair test.** The models learned from 2016-2019 startups and were tested on 3,061 startups
   from 2022-2023. They saw only facts known on the filing date.
4. **Comparison.** A simple rule (number of investors), a basic model (logistic regression) and a
   stronger model (boosted decision trees).

## Results

Tested on 2022-2023 startups, with 95% ranges in brackets:

| Method | Ranking score (0.5 = coin flip) | Raised again, among its top 10% |
|---|---:|---:|
| Guessing | 0.500 | 21.8% |
| Simple rule | 0.531 (0.507 to 0.555) | 22.2% (17.9% to 27.2%) |
| Basic model | 0.578 (0.555 to 0.602) | 29.4% (24.6% to 34.7%) |
| Stronger model | 0.583 (0.557 to 0.607) | 29.4% (24.6% to 34.7%) |

Checks added later, after the first results were known:

- **Later startups raised less, not just later.** Startups from 2022-2023 trail those from
  2016-2019 by 9.8 points after 24 months and 9.9 points after 36.
- **Quick second filings don't change the finding.** About 7% of later raises came within 90 days
  and could be part of the same round. Ignoring them, 28.8% of the model's top picks raised again,
  against 20.6% overall.
- **Extra data didn't clearly help.** Counting directors helped a little on 2024 startups but not
  on 2022-2023. Research grants and Y Combinator covered too few startups to use.

## The list of ten

The website and fact sheets cover ten recent filers. They ranked highest of 369 tech startups that
first filed from July to September 2026 and raised under $2 million.

I made the ranking in December 2026, using only each startup's first filing. Later filings were
already public by then, so the list isn't a prediction made in advance. It's a reading list, not
a buy list.

## Limits

- **Raising again is not the same as success.**
- **The model barely worked on 2024 startups.** On 913 of them, its lead over the simple rule
  could have been luck.
- **Some startups never file Form D.** They are missing, and so are their later raises.
- **A company's first Form D isn't always its first raise.** Some raised money earlier without
  filing one.
- **It can't pick investments.** It knows nothing about the product, the customers or the price.
  This is research, not investment advice.

The project scores companies, not people. Its scripts count how many directors a form lists, but
never load people's names, street addresses or phone numbers.

## Sources

- [SEC Form D Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-d-data-sets),
  January 2011 to September 2026
- [NVCA 2025 Yearbook](https://nvca.org/wp-content/uploads/2025/03/2025-NVCA-Yearbook.pdf), page 12,
  with PitchBook data: yearly US venture funding, as context only
- [SBIR award data](https://www.sbir.gov/data-resources) and the
  [Y Combinator company list](https://github.com/yc-oss/api), for a check on outside data
- The [ten fact sheets](reports/fact_sheets/Top10_Fact_Sheets.pdf) link to each company's own filing

## Reports

1. [Feasibility](reports/PHASE1.md)
2. [Data](reports/PHASE2.md)
3. [Models](reports/PHASE3.md)
4. [Results](reports/PHASE4.md)
5. [Fact sheets](reports/PHASE5.md) for ten recent filers
6. [More data](reports/PHASE6.md), added later
7. [Outside data](reports/PHASE7.md), added later
8. [Extra checks](reports/PHASE8.md), added later: 36 months, 95% ranges, small raises
9. [Quick second filings](reports/PHASE9.md), added later

The original plan is in [PLAN.md](PLAN.md).

## Run it yourself

You need Python 3.14. The commands are for PowerShell on Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The SEC files aren't stored here. Download 2011 Q1 to 2026 Q3 from the SEC page above into
`data/raw`, without unzipping them. `scripts/download.py` can do it for you. The SEC asks scripts
to give a contact, so set the `SEC_CONTACT` environment variable first.

Then run these in order, each with `.\.venv\Scripts\python.exe`:

| Step | Script |
|---|---|
| Build the dataset | `scripts/phase2_data.py` |
| Choose settings, then test | `scripts/phase3_model.py choose`, then `scripts/phase3_model.py test` |
| Stress-test the result | `scripts/phase4_results.py verdict`, `strict` and `facts` |
| Rank recent filers | `scripts/phase5_score.py` |
| Test extra Form D facts | `scripts/phase6_data.py`, then `scripts/phase6_model.py choose` and `test`, then `scripts/phase6_followup.py` |
| Extra checks and the reading list | `scripts/phase8_more_checks.py windows`, `ranges`, `small` and `funding` |
| Check quick second filings | `scripts/phase9_quick_second_filings.py` |
| Make the fact sheets | `scripts/phase5_sheets.py`, then `scripts/make_pdf.ps1` (needs Microsoft Word) |
| Build the website | `website/build.py`, then open `website/index.html` |

GitHub publishes the site from `website/` using
[.github/workflows/publish-site.yml](.github/workflows/publish-site.yml), which copies only the page
and the PDF.

The checks are in `tests/`. Run each one the same way, for example `tests/test_phase2.py`.
