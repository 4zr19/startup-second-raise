# Phase 4: Results

**Verdict: yes, both models beat the simple rule, but the advantage is small.
The stronger model is not clearly better than the basic one. A first Form D
holds a weak clue about raising again, not a reliable forecast.**

**Later update:** on a smaller, fresh group of 2024 startups, the basic model's lead over the
simple rule could have been luck. See [Phase 6](PHASE6.md).

Numbers come from [phase4_verdict.txt](phase4_verdict.txt),
[phase4_strict.txt](phase4_strict.txt), [phase4_facts.txt](phase4_facts.txt) and
[phase3_test.txt](phase3_test.txt). The models are exactly those locked in Phase 3.

## The three conditions

They were set before these checks were run. By then, the overall Phase 3 result was
already known.

| To count as beating the rule, a model must... | Basic | Stronger |
|---|---|---|
| Lead on ranking score and top 10%, with luck unlikely | Yes | Yes |
| Lead in 2022 and in 2023 separately | Yes | Yes |
| Still lead when "raised again" is stricter (sale 90+ days later) | Yes | Yes |

| Ranking score (0.5 = coin flip) | Simple rule | Basic | Stronger |
|---|---:|---:|---:|
| 2022-2023, the main test | 0.531 | 0.578 | 0.583 |
| 2022 only | 0.520 | 0.569 | 0.581 |
| 2023 only | 0.543 | 0.589 | 0.585 |
| 2022-2023, sale 90+ days later | 0.535 | 0.587 | 0.594 |
| 2022-2023, a later raise larger than the first | 0.511 | 0.563 | 0.568 |
| 2020-2021, a period not used before | 0.544 | 0.590 | 0.594 |

We also checked that the simple rule wasn't just a bad pick. None of the 22
one-fact rules scored above 0.531 on 2022-2023.

## What the advantage is worth

Suppose you picked the top 10% of the 3,061 test startups, which is 306:

| Method | Raised again |
|---|---:|
| Guessing | about 67 |
| Simple rule | about 68 |
| Either model | 90 |

That is about 23 more than guessing, but 216 of the 306 still did not raise again
within 24 months.

## Where it is weak

- **Startups that first raised $2 million or more.** Neither model had a clear lead
  here (0.540 and 0.537, against 0.514). This is almost half of the test group.
- **Second half of 2023.** Both leads shrank and could be luck.
- **Top 10% in a single year.** Each model led in both years, but the basic model's
  2022 lead and the stronger model's 2023 lead could be luck.
- **Predicted percentages are too high,** as Phase 3 found. Use the order, not the percentage.

Both models did better on smaller first raises: 0.616 (basic) and 0.621 (stronger)
under $250,000, and 0.621 and 0.605 from $250,000 to $2 million.

## Which details matter

Share of startups that raised again. Every pattern below pointed the same way in both periods.

| Detail on the first form | 2016-2019 | 2022-2023 |
|---|---:|---:|
| *Everyone* | *31.7%* | *21.8%* |
| Delaware company / not Delaware | 33.9% / 24.5% | 22.7% / 15.8% |
| Corporation / LLC | 33.1% / 24.4% | 22.4% / 15.4% |
| 4 or more investors / 0 to 3 | 36.3% / 25.7% | 23.9% / 18.4% |
| Raised $250,000 or more / less | 35.5% / 23.8% | 23.1% / 17.2% |
| Not advertised publicly / advertised (506c) | 32.5% / 16.1% | 22.1% / 14.4% |
| Accredited investors only / others allowed | 32.5% / 19.9% | 22.1% / 14.3% |
| Declined to give revenue / said "no revenue" | 33.5% / 19.7% | 22.6% / 15.6% |
| Based outside California / in California | 32.7% / 28.9% | 22.8% / 18.5% |

- To see what the models rely on, each group of facts was scrambled in turn. Location
  and company type mattered most to both models. Investors, amounts and type of
  offering also mattered. Filing delay and the revenue answer added almost nothing
  once the other facts were known.
- **These are patterns, not causes.** Registering in Delaware won't make a company
  raise again. Startups that plan to raise from venture investors often choose Delaware
  anyway, which is a possible explanation we did not test.
- The advertised and non-accredited groups are small: 132 and 133 startups in 2022-2023.

## Limits

- Raising again is not the same as success. Some startups never file Form D, so
  their later raises count as "no".
- The form says nothing about the product, growth or customers.
- The models learned from 2016-2019. Later years may behave differently.

## For Phase 5

Use the **basic model**. It ranks about as well as the stronger one, and its scoring
can be explained fact by fact. The fact sheets should show a startup's rank, not a
percentage chance, and should say that most top-ranked startups in our test did not
raise again within 24 months.
