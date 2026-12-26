"""Phase 4: does any model really beat the simple rule, and which facts matter?

  python scripts/phase4_results.py verdict   (by year, startup type, other period)
  python scripts/phase4_results.py strict    (stricter meaning of "raised again")
  python scripts/phase4_results.py facts     (which details matter)

The rule and models are exactly those locked in Phase 3. Nothing is re-tuned here.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import rankdata

import formd
import phase2_data as p2
import phase3_model as p3

NAMES = ["Simple rule", "Basic model", "Stronger model"]


def auc(y, p):
    """Ranking score: how often a 'yes' is scored above a 'no'. Ties count half."""
    r, yes = rankdata(p), y.sum()
    return (r[y == 1].sum() - yes * (yes + 1) / 2) / (yes * (len(y) - yes))


def models():
    _, X, y = p3.load(2016, 2019)
    return p3.fitted(json.loads(p3.CHOICES.read_text()), X, y)


def compare(y, P, draws=500, metric=auc):
    """Score of each method, plus each model's lead over the rule with its range."""
    y = np.asarray(y)
    rng = np.random.default_rng(0)
    rows = [np.arange(len(y))] + [rng.integers(0, len(y), len(y)) for _ in range(draws)]
    got = {n: np.array([metric(y[i], P[n][i]) for i in rows]) for n in NAMES}
    out = {"startups": len(y), "raised_again_%": round(y.mean() * 100, 1)}
    out |= {n: round(got[n][0], 3) for n in NAMES}
    for n in NAMES[1:]:
        gap = got[n] - got["Simple rule"]
        lo, hi = np.percentile(gap[1:], [2.5, 97.5])
        out[f"{n.split()[0]} lead"] = f"{gap[0]:+.3f} ({lo:+.3f} to {hi:+.3f})"
    return out


def table(groups, y, P, **kw):
    y = np.asarray(y)
    print(pd.DataFrame({name: compare(y[m], {n: P[n][m] for n in NAMES}, **kw)
                        for name, m in groups.items()}).T.to_string())


def verdict():
    M = models()
    d, X, y = p3.load(2022, 2023)
    P = {n: M[n].score(X) for n in NAMES}
    year, half = d.FILED.str[:4].to_numpy(), (d.FILED.str[5:7] > "06").to_numpy()
    print("Numbers in brackets are the likely range. A range that includes 0 could be luck.\n")
    print("=== 1. Ranking score by year of first filing ===")
    when = {"2022-2023": year > "0", "2022": year == "2022", "2023": year == "2023"}
    table(when | {f"{a} {'second' if b else 'first'} half": (year == a) & (half == b)
                  for a in ("2022", "2023") for b in (False, True)}, y, P)

    print("\n=== 2. Raised again among the top 10%, by year ===")
    table(when, y, P, metric=p3.top_hit_rate)
    print("\n=== 3. Whole test set, picking more or fewer startups ===")
    for share in (.05, .10, .20, .30, .50):
        r = {n: p3.top_hit_rate(y, P[n], share) for n in NAMES}
        print(f"top {share:4.0%} ({share * len(y):5.0f} startups)  guessing {y.mean():.1%}  "
              + "  ".join(f"{n.lower()} {v:.1%}" for n, v in r.items()))

    print("\n=== 4. Ranking score by type of startup, 2022-2023 ===")
    sold = 10 ** X.amount_raised.to_numpy()
    table({"raised under $250k": sold < 250e3,
           "raised $250k to $2m": (sold >= 250e3) & (sold < 2e6),
           "raised $2m or more": sold >= 2e6,
           "corporation": (X.is_llc == 0).to_numpy(), "LLC": (X.is_llc == 1).to_numpy(),
           "California": (X.state == "CA").to_numpy(),
           "everywhere else": (X.state != "CA").to_numpy()}, y, P)

    print("\n=== 5. A different period: startups first filing in 2020-2021 ===")
    d2, X2, y2 = p3.load(2020, 2021)
    P2 = {n: M[n].score(X2) for n in NAMES}
    yr2 = d2.FILED.str[:4].to_numpy()
    table({"2020-2021": yr2 > "0", "2020": yr2 == "2020", "2021": yr2 == "2021"}, y2, P2)


def strict():
    """Answers again, counting only sales that began 90+ days after the first notice."""
    qs = formd.quarters("2022q1", "2025q4")
    with ProcessPoolExecutor(max_workers=4) as pool:
        filings, links = zip(*pool.map(p2.load_one, qs))
    filings, links = pd.concat(filings, ignore_index=True), pd.concat(links, ignore_index=True)
    d, X, y = p3.load(2022, 2023)
    first = d[["CIK", "ACCESSIONNUMBER"]].assign(FILED=pd.to_datetime(d.FILED))
    sep = p2.separate_raises(p2.later_filings(first, filings, links))
    assert (d.CIK.isin(sep.CIK).astype(int) == y).all(), "does not match Phase 2 answers"
    far = sep[sep.FIRST_SALE >= sep.FILED_1ST + pd.Timedelta(days=90)]
    big = sep.merge(d[["CIK", "TOTALAMOUNTSOLD"]], on="CIK", suffixes=("", "_1"))
    big = big[p2.money(big.TOTALAMOUNTSOLD) > p2.money(big.TOTALAMOUNTSOLD_1)]
    M = models()
    P = {n: M[n].score(X) for n in NAMES}
    everyone = np.ones(len(d), bool)
    for text, x in [("our Phase 2 rule", sep), ("sale began 90+ days later", far),
                    ("a later raise was larger than the first", big)]:
        yy = d.CIK.isin(x.CIK).astype(int).to_numpy()
        print(f"\n=== 'Raised again' means: {text} ===")
        table({"ranking": everyone}, yy, P)
        table({"top 10%": everyone}, yy, P, metric=p3.top_hit_rate)


GROUPS = {
    "Investors and minimum cheque": ["investors", "average_per_investor", "minimum_investment",
                                     "non_accredited_investors"],
    "Amount raised and target": ["amount_raised", "amount_sought", "share_of_target_raised",
                                 "no_fixed_target"],
    "Location and company type": ["state", "delaware", "is_llc", "industry", "company_age"],
    "Revenue answer": ["revenue"],
    "Type of offering": ["advertised_publicly_506c", "private_506b", "lasts_over_a_year",
                         "sells_equity", "sells_debt", "sells_options", "paid_sales_fees"],
    "Filing delay": ["days_sale_to_filing"],
}


def facts():
    M = models()
    dtr, Xtr, ytr = p3.load(2016, 2019)
    dte, Xte, yte = p3.load(2022, 2023)
    assert sorted(sum(GROUPS.values(), [])) == sorted(Xte.columns)
    y = yte.to_numpy()

    print("=== 1. Scramble a group of facts: how much ranking score is lost? (2022-2023) ===")
    rng = np.random.default_rng(0)
    rows = {}
    for g, cols in GROUPS.items():
        lost = {n: [] for n in NAMES[1:]}
        for _ in range(20):
            Z = Xte.copy()
            Z[cols] = Xte[cols].to_numpy()[rng.permutation(len(Z))]
            Z = Z.astype(Xte.dtypes)
            for n in lost:
                lost[n].append(auc(y, M[n].score(Xte)) - auc(y, M[n].score(Z)))
        rows[g] = {n: np.mean(v) for n, v in lost.items()}
    print(pd.DataFrame(rows).T.sort_values("Stronger model", ascending=False)
          .map("{:+.3f}".format).to_string())

    print("\n=== 2. Raise-again rate for each fact, then and now ===")

    def split(d, X):
        n = 10 ** X.investors - 1
        sold = 10 ** X.amount_raised
        return {
            "0-3 investors": n < 3.5, "4 or more investors": n > 3.5,
            "raised under $250k": sold < 250e3, "raised $250k or more": sold >= 250e3,
            "raised under 75% of target": X.share_of_target_raised < .75,
            "raised 75%+ of target": X.share_of_target_raised >= .75,
            "no fixed target": X.no_fixed_target == 1,
            "has a minimum investment": X.minimum_investment > 0,
            "no minimum investment": X.minimum_investment == 0,
            "accepts non-accredited investors": X.non_accredited_investors == 1,
            "accredited investors only": X.non_accredited_investors == 0,
            "advertised publicly (506c)": X.advertised_publicly_506c == 1,
            "not advertised": X.advertised_publicly_506c == 0,
            "Delaware company": X.delaware == 1, "not Delaware": X.delaware == 0,
            "LLC": X.is_llc == 1, "corporation": X.is_llc == 0,
            "revenue: declined to say": X.revenue == "declined",
            "revenue: none": X.revenue == "none", "revenue: some": X.revenue == "has revenue",
            "based in California": X.state == "CA", "based elsewhere": X.state != "CA"}
    a, b = split(dtr, Xtr), split(dte, Xte)
    print(pd.DataFrame({k: {"2016-19 startups": a[k].sum(),
                            "2016-19 rate%": round(ytr[a[k]].mean() * 100, 1),
                            "2022-23 startups": b[k].sum(),
                            "2022-23 rate%": round(yte[b[k]].mean() * 100, 1)}
                        for k in a}).T.to_string())
    print(f"everyone: {ytr.mean():.1%} then, {yte.mean():.1%} now")

    print("\n=== 3. Was our simple rule just a bad pick? All 22 one-fact rules on 2022-2023 ===")
    one = pd.Series({f: auc(y, p3.OneFactRule(f).fit(Xtr, ytr).score(Xte)) for f in Xte})
    print(one.sort_values(ascending=False).head(6).round(3).to_string())
    print("(chosen with hindsight, so this flatters the rules)")
    print("models:", {n: round(float(auc(y, M[n].score(Xte))), 3) for n in NAMES})


if __name__ == "__main__":
    {"verdict": verdict, "strict": strict, "facts": facts}[sys.argv[1]]()
