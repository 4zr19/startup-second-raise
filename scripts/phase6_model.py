"""Phase 6, step 2: do the new facts make the models better?

  python scripts/phase6_model.py choose   (uses 2016-2021 only)
  python scripts/phase6_model.py test     (one look at January-September 2024)

Rule set in advance: the new facts count as better only if the basic model's gain in
ranking score on 2024 is unlikely to be luck (the likely range stays above zero).
"""
import json
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss

import features
import phase3_model as p3
from phase4_results import auc
from phase6_data import BLOCKS, DATA, OUT

CHOICES = DATA / "phase6_choices.json"
SETS = {"old facts only": [], "+ people": ["people"], "+ form boxes": ["form"],
        "+ market": ["market"], "+ all new facts": ["people", "form", "market"]}
STRONG = [(3, 60, 100), (6, 60, 100), (6, 150, 100), (12, 60, 100)]


def load(first_year, last_year):
    d = pd.read_csv(OUT, dtype=str, keep_default_na=False)
    d = d[d.FILED.str[:4].astype(int).between(first_year, last_year)].reset_index(drop=True)
    new = d[sum(BLOCKS.values(), [])].astype(float)
    for c in ("people_listed", "directors", "outside_directors", "executives"):
        new[c] = np.log1p(new[c])  # so one form listing 40 people can't dominate
    return d, pd.concat([features.build(d), new], axis=1), d.RAISED_AGAIN.astype(int)


def columns(X, blocks):
    drop = sum((cols for b, cols in BLOCKS.items() if b not in blocks), [])
    return X.drop(columns=drop)


def choose():
    d, X, y = load(2016, 2021)
    year = d.FILED.str[:4].astype(int)
    # Copy real life: to score year Y, learn only from years whose answers were known by then.
    folds = [((year <= y0 - 3).to_numpy(), (year == y0).to_numpy()) for y0 in (2019, 2020, 2021)]
    print(f"Using 2016-2021 only: {len(d):,} startups. Each option is scored on 2019, 2020 and")
    print("2021, learning only from startups whose answers were known when that year began.\n")

    def cv(blocks, make):
        Z = columns(X, blocks)
        return np.mean([auc(y[v].to_numpy(), make().fit(Z[t], y[t]).score(Z[v])) for t, v in folds])

    picked = {}
    for kind, options, make in [
            ("basic", (10, 30, 100, 300, 1000), lambda o: p3.basic(o)),
            ("strong", STRONG, lambda o: p3.strong(*o))]:
        best = {}
        for name, blocks in SETS.items():
            scores = {o: cv(blocks, lambda o=o: make(o)) for o in options}
            top = max(scores, key=scores.get)
            best[name] = (scores[top], top)
        print(f"{kind.upper()} MODEL: ranking score on past years, best setting for each set of facts")
        for name, (s, o) in best.items():
            print(f"  {name:18s}{s:.4f}  ({s - best['old facts only'][0]:+.4f})  setting {o}")
        new = max((n for n in SETS if SETS[n]), key=lambda n: best[n][0])
        picked[kind] = {"new_set": new, "settings": {n: best[n][1] for n in SETS}}
        print(f"  -> locked in for the test: '{new}'\n")
    CHOICES.write_text(json.dumps(picked))


def gaps(y, scores, pairs, draws=1000):
    rng = np.random.default_rng(0)
    rows = [np.arange(len(y))] + [rng.integers(0, len(y), len(y)) for _ in range(draws)]
    for label, f in [("ranking score", auc), ("top-10% hit rate", p3.top_hit_rate)]:
        got = {n: np.array([f(y[i], scores[n][i]) for i in rows]) for n in {*sum(pairs, ())}}
        for a, b in pairs:
            g = got[a] - got[b]
            lo, hi = np.percentile(g[1:], [2.5, 97.5])
            word = "better" if lo > 0 else "worse" if hi < 0 else "could be luck"
            print(f"  {label:17s}{a} minus {b}: {g[0]:+.3f} ({lo:+.3f} to {hi:+.3f})  {word}")


def fit_all(picked, X, y, Z):
    make = {"basic": p3.basic, "strong": lambda o: p3.strong(*o)}
    out = {}
    for kind, name in (("basic", "Basic"), ("strong", "Stronger")):
        for tag, s in (("old", "old facts only"), ("new", picked[kind]["new_set"])):
            m = make[kind](picked[kind]["settings"][s])
            out[f"{name}, {tag} facts"] = m.fit(columns(X, SETS[s]), y).score(columns(Z, SETS[s]))
    return out


PAIRS = [("Basic, new facts", "Basic, old facts"), ("Stronger, new facts", "Stronger, old facts"),
         ("Basic, new facts", "Simple rule")]


def report(title, y, scores):
    print(f"\n=== {title}: {len(y):,} startups, {y.mean():.1%} raised again ===")
    print(pd.DataFrame({n: {"ranking_score": auc(y, p), "top_10%_hit_rate": p3.top_hit_rate(y, p),
                            "average_prediction": p.mean(), "error": brier_score_loss(y, p)}
                        for n, p in scores.items()}).T.round(3).to_string())
    gaps(y, scores, PAIRS)


def test():
    picked = json.loads(CHOICES.read_text())
    _, X, y = load(2016, 2021)
    dt, Z, yt = load(2024, 2024)
    yt = yt.to_numpy()
    print(f"Learn from {len(X):,} startups (2016-2021, all answers known before 2024).")
    print("Locked before the test:", {k: v["new_set"] for k, v in picked.items()})

    scores = {"Simple rule": p3.OneFactRule("investors").fit(X, y).score(Z)}
    old = json.loads(p3.CHOICES.read_text())
    _, X0, y0 = load(2016, 2019)
    scores["Phase 3 basic model, unchanged"] = (
        p3.basic(old["alpha"]).fit(columns(X0, []), y0).score(columns(Z, [])))
    scores |= fit_all(picked, X, y, Z)
    report(f"FRESH TEST, {dt.FILED.min()} to {dt.FILED.max()}", yt, scores)

    print("\n=== Which new facts helped? Basic model on 2024 (looked at after the main test) ===")
    base = None
    for name, blocks in SETS.items():
        p = p3.basic(picked["basic"]["settings"][name]).fit(
            columns(X, blocks), y).score(columns(Z, blocks))
        base = auc(yt, p) if base is None else base
        print(f"  {name:18s}{auc(yt, p):.3f}  ({auc(yt, p) - base:+.3f})")

    _, W, yw = load(2022, 2023)
    s = {"Simple rule": p3.OneFactRule("investors").fit(X0, y0).score(W)}
    report("SECOND OPINION, 2022-2023 (seen before, learning from 2016-2019)",
           yw.to_numpy(), s | fit_all(picked, X0, y0, W))


if __name__ == "__main__":
    {"choose": choose, "test": test}[sys.argv[1]]()
