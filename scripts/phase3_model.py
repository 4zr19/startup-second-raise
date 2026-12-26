"""Phase 3: compare a simple rule, a basic model and one stronger model.

Step 1:  python scripts/phase3_model.py choose   (uses 2016-2019 only)
Step 2:  python scripts/phase3_model.py test     (one look at 2022-2023)

Train 2016-2019, test 2022-2023. The two-year gap is on purpose: by 1 January 2022
every 2016-2019 answer was already known, so the test copies real life.
"""
import itertools
import json
import sys

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

import features
import formd

DATA = formd.RAW.parent
CHOICES = DATA / "phase3_choices.json"
SEED = 0


class OneFactRule:
    """Look up the past raise-again rate for one fact, e.g. number of investors."""

    def __init__(self, fact):
        self.fact = fact

    def groups(self, X):
        x = X[self.fact]
        if self.edges is None:
            return x.astype(str)
        return pd.Series(np.searchsorted(self.edges, x.fillna(-1), side="left"), x.index)

    def fit(self, X, y):
        x = X[self.fact]
        self.edges = None
        if self.fact not in features.CATEGORIES and x.nunique() > 6:
            self.edges = np.unique(x.quantile([.2, .4, .6, .8]))  # five equal groups
        g = self.groups(X)
        self.base = y.mean()
        self.table = y.groupby(g).agg(["mean", "size"])
        # Pull tiny groups toward the average so a handful of companies can't mislead.
        self.rate = ((self.table["mean"] * self.table["size"] + 50 * self.base)
                     / (self.table["size"] + 50))
        return self

    def score(self, X):
        return self.groups(X).map(self.rate).fillna(self.base).to_numpy(float)


class Model:
    """Small wrapper so models and the rule are used the same way."""

    def __init__(self, pipe):
        self.pipe = pipe

    def fit(self, X, y):
        self.pipe.fit(X, y)
        return self

    def score(self, X):
        return self.pipe.predict_proba(X)[:, 1]


def basic(alpha):
    numbers = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    prep = ColumnTransformer(
        [("cat", OneHotEncoder(handle_unknown="ignore"), features.CATEGORIES)],
        remainder=numbers)
    return Model(make_pipeline(prep, LogisticRegression(alpha=alpha, max_iter=2000)))


def strong(leaves, trees, min_leaf):
    prep = ColumnTransformer(
        [("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan),
          features.CATEGORIES)], remainder="passthrough")
    return Model(make_pipeline(prep, HistGradientBoostingClassifier(
        learning_rate=0.05, max_iter=trees, max_leaf_nodes=leaves, min_samples_leaf=min_leaf,
        l2_regularization=1.0, max_features=0.5, early_stopping=False,
        categorical_features=[0, 1, 2], random_state=SEED)))


def load(first_year, last_year):
    d = pd.read_csv(DATA / "first_time_filers.csv", dtype=str, keep_default_na=False)
    d = d[d.FILED.str[:4].astype(int).between(first_year, last_year)].reset_index(drop=True)
    return d, features.build(d), d.RAISED_AGAIN.astype(int)


def top_hit_rate(y, p, share=0.10):
    """Raise-again rate among the highest-scored 10%. Ties are split fairly."""
    k = share * len(y)
    g = pd.DataFrame({"y": np.asarray(y), "p": p}).groupby("p").y.agg(["sum", "size"])[::-1]
    taken = np.minimum(g["size"], (k - g["size"].cumsum().shift(fill_value=0)).clip(lower=0))
    return float((g["sum"] / g["size"] * taken).sum() / k)


def choose():
    d, X, y = load(2016, 2019)
    year = d.FILED.str[:4].astype(int)
    folds = [(year <= 2017, year == 2018), (year <= 2018, year == 2019)]
    print(f"Using 2016-2019 only: {len(d):,} companies, {y.mean():.1%} raised again")
    print("Each option learns from earlier years and is scored on 2018, then 2019.\n")

    def cv(make):
        return float(np.mean([roc_auc_score(y[v], make().fit(X[t], y[t]).score(X[v]))
                              for t, v in folds]))

    facts = pd.Series({f: cv(lambda f=f: OneFactRule(f)) for f in X}).sort_values(ascending=False)
    print("SIMPLE RULE: best single fact (ranking score; 0.500 = guessing)")
    print(facts.head(8).round(3).to_string())
    alphas = pd.Series({a: cv(lambda a=a: basic(a)) for a in (1, 10, 100, 1000)})
    print("\nBASIC MODEL (logistic regression), by caution setting")
    print(alphas.round(4).to_string())
    grid = pd.Series({k: cv(lambda k=k: strong(*k))
                      for k in itertools.product((3, 6, 12), (60, 150), (30, 100))})
    grid.index.names = ["leaves", "trees", "min_leaf"]
    grid = grid.sort_values(ascending=False)
    print("\nSTRONGER MODEL (boosted decision trees), best settings first")
    print(grid.head(5).round(4).to_string())
    picked = {"rule_fact": facts.index[0], "alpha": int(alphas.idxmax()),
              "strong": [int(v) for v in grid.index[0]]}
    CHOICES.write_text(json.dumps(picked))
    print("\nLocked in:", picked)

    rng = np.random.default_rng(SEED)
    shuffled = pd.Series(rng.permutation(y), index=y.index)
    t, v = folds[1]
    s = strong(*picked["strong"]).fit(X[t], shuffled[t]).score(X[v])
    print(f"Cheat check: with answers shuffled, the stronger model scores "
          f"{roc_auc_score(y[v], s):.3f} (should be near 0.500)")


def fitted(picked, X, y):
    return {"Simple rule": OneFactRule(picked["rule_fact"]).fit(X, y),
            "Basic model": basic(picked["alpha"]).fit(X, y),
            "Stronger model": strong(*picked["strong"]).fit(X, y)}


def test():
    picked = json.loads(CHOICES.read_text())
    dtr, Xtr, ytr = load(2016, 2019)
    dte, Xte, yte = load(2022, 2023)
    known = (pd.to_datetime(dtr.FILED).max() + pd.DateOffset(months=24)).date()
    print(f"Learn: {len(dtr):,} companies from 2016-2019, {ytr.mean():.1%} raised again "
          f"(all answers known by {known})")
    print(f"Test:  {len(dte):,} companies from 2022-2023, {yte.mean():.1%} raised again "
          f"(first filed {dte.FILED.min()})")
    print("Choices locked before the test:", picked)
    models = fitted(picked, Xtr, ytr)
    P = {name: m.score(Xte) for name, m in models.items()}

    rule = models["Simple rule"]
    print(f"\nThe simple rule in full ({picked['rule_fact']}), learned from 2016-2019:")
    t = rule.table.copy()
    t.columns = ["past_rate", "companies"]
    if rule.edges is not None:
        # The investors input is log10(count + 1), so undo that for display.
        plus = 1 if picked["rule_fact"] in ("investors", "minimum_investment") else 0
        t.index = [f"up to {10 ** e - plus:,.0f}" for e in rule.edges] + ["more than that"]
    print(t.round(3).to_string())

    print("\n=== Results on 2022-2023 ===")
    rows = {"Guessing": [0.5, yte.mean(), ytr.mean(),
                         brier_score_loss(yte, np.full(len(yte), ytr.mean()))]}
    for name, p in P.items():
        rows[name] = [roc_auc_score(yte, p), top_hit_rate(yte, p), p.mean(),
                      brier_score_loss(yte, p)]
    print(pd.DataFrame(rows, index=["ranking_score", "top_10%_hit_rate", "average_prediction",
                                    "error(lower=better)"]).T.round(3).to_string())
    print(f"Actual raise-again rate: {yte.mean():.3f}")

    print("\n=== Could the gaps be luck? 1,000 re-draws of the test companies ===")
    rng = np.random.default_rng(SEED)
    y = yte.to_numpy()
    draws = [np.arange(len(y))] + [rng.integers(0, len(y), len(y)) for _ in range(1000)]
    for label, f, floor in [("ranking score", roc_auc_score, lambda yy: 0.5),
                            ("top-10% hit rate", top_hit_rate, np.mean)]:
        # First value is the real test set; the rest are the re-draws.
        got = {name: np.array([f(y[i], p[i]) for i in draws]) for name, p in P.items()}
        got["Guessing"] = np.array([floor(y[i]) for i in draws])
        for one, two in [("Simple rule", "Guessing"), ("Basic model", "Simple rule"),
                         ("Stronger model", "Simple rule"), ("Stronger model", "Basic model")]:
            gap = got[one] - got[two]
            lo, hi = np.percentile(gap[1:], [2.5, 97.5])
            print(f"{label:17s}{one + ' minus ' + two:34s}{gap[0]:+.3f}"
                  f"   likely range {lo:+.3f} to {hi:+.3f}")
    dte[["CIK", "ACCESSIONNUMBER", "FILED", "RAISED_AGAIN"]].assign(
        **{k.lower().replace(" ", "_"): v for k, v in P.items()}
    ).to_csv(DATA / "phase3_test_scores.csv", index=False)


if __name__ == "__main__":
    {"choose": choose, "test": test}[sys.argv[1]]()
