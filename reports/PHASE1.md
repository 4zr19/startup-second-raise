# Phase 1: Feasibility

**Recommendation: continue, with the four changes below.**

Source: ten quarterly files from the SEC's
[Form D Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-d-data-sets):
2019 Q1 to 2021 Q1, plus 2026 Q3. Every number comes from
[phase1_output.txt](phase1_output.txt) or [phase1_checks.txt](phase1_checks.txt).

## What Form D is

A US company that raises money privately, without a public share sale, usually
has to send the SEC a short notice called Form D. The ten files hold 122,725 of them.

- **What it tells us:** company name, state, company type, age if five years or
  less, industry box ticked, amount sought and sold, number of investors,
  type of security, and date of first sale.
- **What it doesn't:** what the product is, how fast the company is growing, or
  who the customers are. 84% of the tech startups declined to give their revenue.
- **What we ignore:** the tables of people's names, street addresses and phone
  numbers are in the SEC files, but our scripts never load them. (Phase 6 later reads
  the role boxes in the people table, to count directors. It never reads names.)

## From all filings to tech startups

| Step | 2019 Q1 | 2026 Q3 | All 10 quarters |
|---|---:|---:|---:|
| All filings | 12,242 | 15,952 | 122,725 |
| New notices only (drop amendments) | 6,751 | 10,291 | 75,198 |
| Drop investment funds | 4,063 | 3,777 | 40,237 |
| Drop real estate and construction | 3,040 | 2,911 | 30,882 |
| Keep technology industries | 984 | 1,038 | 9,983 |
| Drop mergers and acquisitions | 960 | 1,008 | 9,693 |
| Keep companies five years old or less | 704 | 759 | 7,008 |
| Keep corporations and LLCs | **691** | **753** | **6,904** |

"Technology" means the company ticked Other Technology, Computers or
Telecommunications. Biotech and health are left out. A software company that
ticked "Other" or "Business Services" is missed.

## Can we see a later raise?

Trial group: the 665 tech startups that filed a new notice in 2019 Q1, followed for 24 months.

| Within 24 months | Companies | Share |
|---|---:|---:|
| Filed anything, amendments included | 274 | 41.2% |
| Filed a new notice | 219 | 32.9% |
| Filed a new notice for a sale that began after the first notice | 197 | **29.6%** |

Counting amendments would have inflated the answer from 30% to 41%.

## Problems found

1. **Many of these are not first-time filers.** 48% of the trial group already had
   an SEC company number before January 2019. That doesn't prove an earlier
   Form D, but in 2021 Q1 at least 35% had filed one in 2019 or 2020. We need
   older files to remove them.
2. **Some first notices had raised nothing yet.** 72 of 665 showed $0 sold. A later
   raise by one of these isn't raising "again".
3. **A few investment vehicles slip through.** About 0.3% have names like "Fund" or "SPV".
4. **Some forms are late.** 38% were filed more than 15 days after the first sale.
   We must start the 24-month clock at the filing date, not the sale date.

Keeping only newly registered companies that had raised something, the rate is
72 of 285, or **25.3%**.

## Changes for Phase 2

1. Use files back to 2011 to confirm that a filing really is the company's first.
   Our startups are at most five years old, so a 2016 filer was founded in 2011 or later.
2. Require more than $0 sold on the first notice.
3. Remove names that are clearly investment vehicles.
4. Start the clock at the filing date, and count a raise as separate only if its
   first sale came after the first notice was filed.

**Rough size:** if every quarter from 2016 to 2023 looked like 2019 Q1, that's about
9,000 first-time filers, of which about 2,300 raised again. That is enough to
train and test on. It's an estimate, not a count.

## Limits

- **Raising again is not the same as success.** Weak companies can raise again,
  and strong ones may not need to.
- **Some startups never file Form D,** so they are missing here, and a later raise
  with no filing looks like "did not raise again".
- A company that re-registers under a new SEC number looks like a new company.
- The SEC publishes the forms as filed and doesn't guarantee they are accurate.
- We haven't yet tested whether any detail predicts raising again. That's Phase 3.
