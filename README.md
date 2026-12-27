# Which startups raise money again?

This project tests which details in a tech startup's first SEC Form D filing predict
that it raises money again within 24 months.

**Answer: a first Form D gives a real but weak clue.** Two models beat a simple rule on
startups they had never seen, but only by a little. On a smaller, fresh group of 913 startups
from 2024, the basic model's lead over the simple rule could have been luck.

| Method, tested on 3,061 startups from 2022-2023 | Ranking score (0.5 = coin flip) | Raised again, among its top 10% |
|---|---:|---:|
| Guessing | 0.500 | 21.8% |
| Simple rule (number of investors) | 0.531 | 22.2% |
| Basic model (logistic regression) | 0.578 | 29.4% |
| Stronger model (boosted decision trees) | 0.583 | 29.4% |

## Reports

1. [Feasibility](reports/PHASE1.md)
2. [Data](reports/PHASE2.md): 12,025 first-time filers from 2016 to 2023, of which 29.5% raised again
3. [Models](reports/PHASE3.md)
4. [Results](reports/PHASE4.md)
5. [Fact sheets](reports/PHASE5.md) for ten recent filers
6. [More data](reports/PHASE6.md): counting directors helped a little on 2024 startups, but not on 2022-2023
7. [Outside data](reports/PHASE7.md): research grants and Y Combinator cover too few startups to help
8. [Extra checks](reports/PHASE8.md), added later: later startups raised less, not just later
9. [Quick second filings](reports/PHASE9.md), added later: ignoring those within 90 days doesn't change the finding

The original plan is in [PLAN.md](PLAN.md).

## Keep in mind

- Raising again is not the same as success.
- Some startups never file Form D, so they and their later raises are missing.
- The rankings are weak evidence and are not investment advice.
- The project scores companies, not people. Its scripts count how many directors a form lists,
  but never load people's names, street addresses or phone numbers.

## Run it yourself

You need Python 3.14. The commands are for PowerShell on Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The SEC files aren't stored here. Download 2011 Q1 to 2026 Q3 from the SEC's
[Form D Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-d-data-sets)
page into `data/raw`, without unzipping them. `scripts/download.py` can do it for you.
The SEC asks scripts to give a contact, so set the `SEC_CONTACT` environment variable first.

Then run these in order, each with `.\.venv\Scripts\python.exe`:

| Step | Script |
|---|---|
| Build the dataset | `scripts/phase2_data.py` |
| Choose settings, then test | `scripts/phase3_model.py choose`, then `scripts/phase3_model.py test` |
| Stress-test the result | `scripts/phase4_results.py verdict`, `strict` and `facts` |
| Rank recent filers | `scripts/phase5_score.py`, then `scripts/phase8_more_checks.py small` |
| Make the fact sheets | `scripts/phase5_sheets.py`, then `scripts/make_pdf.ps1` (needs Microsoft Word) |

To repeat the extra-data test, run `scripts/phase6_data.py`, then `scripts/phase6_model.py choose`,
`scripts/phase6_model.py test` and `scripts/phase6_followup.py`.

The checks are in `tests/`.
