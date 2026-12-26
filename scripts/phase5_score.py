"""Phase 5, step 1: rank first-time tech startup filers from 2026 Q3.
Usage: python scripts/phase5_score.py

Uses the basic model exactly as tested in Phases 3 and 4 (learned from 2016-2019).
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import features
import formd
import phase2_data as p2
import phase3_model as p3

START, END, LAST_FILE = "2026-07-01", "2026-09-30", "2026q3"
OUT = formd.RAW.parent / "phase5_scores.csv"


def pushes(model, X, Xtrain):
    """How far each fact moves a startup's score up or down, compared with the
    average 2016-2019 startup. The basic model simply adds these up."""
    prep, logit = model.pipe[0], model.pipe[-1]
    names = [n.split("__", 1)[1] for n in prep.get_feature_names_out()]

    def parts(Z):
        A = prep.transform(Z)
        A = A.toarray() if hasattr(A, "toarray") else np.asarray(A)
        return pd.DataFrame(A * logit.coef_[0], columns=names, index=Z.index)

    diff = parts(X) - parts(Xtrain).mean()
    owner = [next((c for c in features.CATEGORIES if n.startswith(c + "_")), n) for n in names]
    out = diff.T.groupby(owner).sum().T
    assert set(out.columns) == set(X.columns)
    # The pushes must add up to the model's own score.
    whole = model.pipe.decision_function(X) - model.pipe.decision_function(Xtrain).mean()
    assert np.allclose(out.sum(axis=1), whole), "pushes do not add up to the score"
    return out


def main():
    with ProcessPoolExecutor(max_workers=4) as pool:
        filings, links = zip(*pool.map(p2.load_one, formd.quarters("2011q1", LAST_FILE)))
    filings, links = pd.concat(filings, ignore_index=True), pd.concat(links, ignore_index=True)
    first, funnel = p2.first_time_filers(filings, links, START, END)
    print("=== First-time tech startup filers, July to September 2026 ===")
    for step, n in funnel:
        print(f"{step:28s}{n:6,d}")

    first = first.reset_index(drop=True)
    X = features.build(first)
    _, Xtr, ytr = p3.load(2016, 2019)
    picked = json.loads(p3.CHOICES.read_text())
    model = p3.basic(picked["alpha"]).fit(Xtr, ytr)
    first["SCORE"] = model.score(X)
    first["RANK"] = first.SCORE.rank(ascending=False, method="first").astype(int)
    first["SOURCE"] = [f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{a.replace('-', '')}/"
                       for c, a in zip(first.CIK, first.ACCESSIONNUMBER)]
    push = pushes(model, X, Xtr).add_prefix("PUSH_")
    out = pd.concat([first[["RANK", "SCORE", *p2.FACTS, "SOURCE"]], push], axis=1)
    out.sort_values("RANK").to_csv(OUT, index=False)

    pd.set_option("display.width", 220)
    print("\n=== Top 10 ===")
    print(out.sort_values("RANK").head(10)[["RANK", "ENTITYNAME", "STATEORCOUNTRY", "FILED",
          "TOTALAMOUNTSOLD", "TOTALOFFERINGAMOUNT", "TOTALNUMBERALREADYINVESTED",
          "SCORE"]].round(3).to_string(index=False))
    s = out.sort_values("RANK").SCORE.to_numpy()
    print(f"scores: 1st {s[0]:.3f}, 10th {s[9]:.3f}, 11th {s[10]:.3f}, 20th {s[19]:.3f}, "
          f"middle {np.median(s):.3f}")

    print("\n=== How did a 'top 10 of the quarter' do in our 2022-2023 test? ===")
    t = pd.read_csv(formd.RAW.parent / "phase3_test_scores.csv", parse_dates=["FILED"])
    t["Q"] = t.FILED.dt.to_period("Q")
    top = t.sort_values("basic_model", ascending=False).groupby("Q").head(10)
    print(top.groupby("Q").RAISED_AGAIN.sum().rename("raised again, out of 10").to_string())
    print(f"total {top.RAISED_AGAIN.sum()} of {len(top)} ({top.RAISED_AGAIN.mean():.1%}); "
          f"all startups {t.RAISED_AGAIN.mean():.1%}")

    print("\n=== Would a differently trained model pick the same ten? ===")
    _, X8, y8 = p3.load(2016, 2023)
    mine = set(out.nsmallest(10, "RANK").CIK)
    for name, m in [("basic model, learned from 2016-2023", p3.basic(picked["alpha"]).fit(X8, y8)),
                    ("stronger model, learned from 2016-2019",
                     p3.strong(*picked["strong"]).fit(Xtr, ytr))]:
        order = first.CIK[np.argsort(-m.score(X), kind="stable")]
        print(f"{name}: {len(mine & set(order[:10]))} of 10 also in its top 10, "
              f"{len(mine & set(order[:50]))} in its top 50")

    print("\n=== Do 2026 startups look like the ones the model learned from? ===")
    n, a = 10 ** X.investors - 1, 10 ** X.amount_raised
    n0, a0 = 10 ** Xtr.investors - 1, 10 ** Xtr.amount_raised
    print(pd.DataFrame({"2016-19": [a0.median(), n0.median(), Xtr.delaware.mean(), Xtr.is_llc.mean()],
                        "2026 Q3": [a.median(), n.median(), X.delaware.mean(), X.is_llc.mean()]},
                       index=["median raised $", "median investors", "Delaware share",
                              "LLC share"]).round(2).to_string())


if __name__ == "__main__":
    main()
