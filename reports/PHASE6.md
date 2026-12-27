# Phase 6: Does more data help?

**Result: counting directors and executives gave a small gain on fresh 2024 startups,
but no gain on 2022-2023. It's promising, not proven. The 2024 test also showed that
all the models are weaker on newer startups than we thought.**

Numbers come from [phase6_choose.txt](phase6_choose.txt), [phase6_test.txt](phase6_test.txt)
and [phase6_followup.txt](phase6_followup.txt).

## What was added

All of it is free, comes from the SEC files we already had, and was known on the filing date.

| New facts | What they are |
|---|---|
| People | How many directors, executives and promoters the form lists |
| Form boxes | Broker involved, convertible securities, other securities, money paid to insiders |
| Market | Growth in tech startup filings, and how often recent startups were raising again |

For the people counts, the scripts read only the role boxes in the SEC's table of
people. They never read names or addresses.

## How the test worked

- **Learn from** 8,964 startups that first filed in 2016-2021.
- **Fresh test:** 913 startups that first filed from January to September 2024. None had
  been used before, and each has had a full 24 months.
- **Rule set in advance:** the new facts count as better only if the basic model's gain in
  ranking score is unlikely to be luck.
- **Choices made on 2016-2021 only:** people facts for the basic model, and all the new
  facts for the stronger model.

## Results on 2024

23.1% of these startups raised again.

| | Ranking score | Raised again, among its top 10% |
|---|---:|---:|
| Guessing | 0.500 | 23.1% |
| Simple rule | 0.545 | 27.0% |
| Basic model, old facts | 0.544 | 28.5% |
| **Basic model, new facts** | **0.570** | **31.8%** |
| Stronger model, old facts | 0.551 | 31.8% |
| Stronger model, new facts | 0.567 | 29.9% |

The basic model's gain is +0.026, with a likely range of +0.005 to +0.049. **That passes
the rule set in advance.**

## Why we're still cautious

- **There was no gain on 2022-2023.** The basic model scored 0.578 with and without the
  new facts. We had seen those years before, but there are three times as many startups.
- **The top-10% result is unclear.** It rose by 3.3 points, but the likely range runs from
  7.3 points worse to 13.5 points better.
- **The stronger model's gain could be luck** (+0.015, range -0.004 to +0.036).
- **The market facts didn't help.** They slightly lowered the score on past years and on 2024.

## The more important finding

On 2024 startups, the unchanged Phase 3 model scored 0.546, down from 0.578 on 2022-2023.
Its lead over the Phase 3 simple rule was only +0.011, with a likely range of -0.030 to
+0.050, so **we can't say it beat the simple rule on 2024**. Even the improved basic model's
lead over the simple rule on 2024 could be luck (+0.025, range -0.021 to +0.071).

The 2024 group is small, so this doesn't overturn Phase 4. It does make that verdict
less certain.

## The outside-director clue

An outside director is one who isn't also an executive. They are often there on behalf of
investors, though the form doesn't say so.

| Outside directors | 2016-2021 | 2022-2023 | 2024 |
|---|---:|---:|---:|
| None | 29.8% | 21.6% | 20.9% |
| 1 | 32.9% | 19.7% | 24.2% |
| 2 or more | 36.0% | 24.0% | 26.0% |

Startups with two or more raised again most often in every period. It's a pattern, not a cause.

## What this means

- The fact sheets still use the original model. The gain isn't solid enough to justify
  re-ranking them.
- These 2024 startups have now been used, so they can't serve as a fresh test again.
- Free facts from the form seem close to their limit. A bigger improvement would probably
  need different information, such as who invested or what the company does. That is a
  judgment, not something we tested.
- As before, raising again is not the same as success, and some startups never file.
