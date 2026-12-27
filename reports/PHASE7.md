# Phase 7: Would grants or Y Combinator help?

**Result: no, so we stopped before building a new model.** The two lists cover 3.9% of our
startups, below the 5% bar set before counting. The startups they do cover didn't clearly
raise again more often.

Numbers come from [phase7_coverage.txt](phase7_coverage.txt).

## What was tried

| List | Source | Size |
|---|---|---|
| Government research grants (SBIR and STTR) | [sbir.gov](https://www.sbir.gov/data-resources) | 219,784 awards |
| Y Combinator companies | [yc-oss](https://github.com/yc-oss/api), an unofficial copy | 6,425 companies |

Both were downloaded on December 26, 2026 and stay in the `data` folder, which is not on
GitHub. The grants file came with people's names, emails and phone numbers. We kept eight
columns about the company and the award, and deleted the rest.

A startup counts as matched only if its name is the same once endings such as "Inc." are
dropped, and the grant or Y Combinator batch came **before** its first Form D. Grants also
need the same state.

## Results

Coverage is for all 12,938 startups. Raise-again rates use 2016-2021 only.

| | Share of startups covered | Raised again | Other startups | Gap, with likely range |
|---|---:|---:|---:|---|
| Had a grant | 1.9% | 36.5% of 167 | 32.1% | +4.4 points (-3.0 to +11.8) |
| Y Combinator | 2.0% | 31.1% of 164 | 32.2% | -1.1 points (-8.3 to +6.1) |
| Either | 3.9% | 33.7% of 329 | 32.1% | +1.6 points (-3.6 to +6.8) |

All three gaps could be luck. Used on its own, each fact gets a ranking score between 0.500
and 0.502, where 0.5 is a coin flip.

**Was our name matching too strict?** We checked after the verdict by also ignoring words
such as "Labs" and "AI". That covered 5.0%, but the gap shrank to 32.6% against 32.2%. Better
matching probably wouldn't change the answer.

## Another idea that failed

Small investment funds are sometimes named after the startup they back, and they file Form D
too. In a quick check, 158 of 12,938 startups (about 1%) were named in a fund's filing before
their own. In 2016-2021, 28% of the 78 matched startups raised again, against 32% of the others.

## Keep in mind

- Some real matches are missed, because a company's legal name can differ from its brand name.
- Grants may help a little. There are too few matches here to tell.
- This doesn't mean Y Combinator or grants don't help startups. It means they don't help us
  predict **a second Form D filing**. Startups that raise again without filing count as "did
  not raise again" here, whichever facts we add.
