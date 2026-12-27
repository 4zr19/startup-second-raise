"""Phase 8 (added later): four extra checks. The models are exactly those locked in Phase 3.

  python scripts/phase8_more_checks.py windows   (24 against 36 months)
  python scripts/phase8_more_checks.py ranges    (95% ranges for the main results)
  python scripts/phase8_more_checks.py small     (first raises under $2M, and the reading list)
  python scripts/phase8_more_checks.py funding   (US venture totals, as context)

Rules set before running:
  windows  "Just later" means at least half of the gap between 2016-2019 and 2022-2023
           filers closes by month 36. Otherwise they raised less, within 36 months.
  small    The reading list changes only if, for first raises under $2M, the basic model
           (1) leads the simple rule in ranking score on 2022-2023, with a 95% range above
           zero, and (2) is also ahead on January-September 2024.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import binomtest

import formd
import phase2_data as p2
import phase3_model as p3
import phase6_model as m6
from phase4_results import NAMES, auc, compare, models

DATA = formd.RAW.parent
WINDOWS, LIST = DATA / "phase8_windows.csv", DATA / "phase8_reading_list.csv"
FUNDING = DATA.parent / "reports" / "us_vc_funding.csv"
LAST_DAY = pd.Timestamp("2026-09-30")  # the end of our data
SMALL = 2_000_000


def share(k, n):
    """A share with its 95% range (Wilson method)."""
    ci = binomtest(int(k), int(n)).proportion_ci(method="wilson")
    return f"{k / n:.1%} ({ci.low:.1%} to {ci.high:.1%})"


def span(x):
    return np.percentile(x, [2.5, 97.5])


def windows():
    d = pd.read_csv(DATA / "phase6_filers.csv", dtype=str, keep_default_na=False)
    d["FILED"] = pd.to_datetime(d.FILED)
    d = d[d.FILED + pd.DateOffset(months=36) <= LAST_DAY].reset_index(drop=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        filings, links = zip(*pool.map(p2.load_one, formd.quarters("2016q1", "2026q3")))
    filings, links = pd.concat(filings, ignore_index=True), pd.concat(links, ignore_index=True)
    first = d[["CIK", "ACCESSIONNUMBER", "FILED"]]
    for m in (24, 36):
        found = p2.separate_raises(p2.later_filings(first, filings, links, months=m))
        d[f"R{m}"] = d.CIK.isin(found.CIK).astype(int)
    assert (d.R24 == d.RAISED_AGAIN.astype(int)).all(), "24-month answers don't match Phase 2"
    d[["CIK", "FILED", "R24", "R36"]].to_csv(WINDOWS, index=False)

    year = d.FILED.dt.year
    print(f"{len(d):,} startups with a full 36 months, first filed {d.FILED.min():%Y-%m-%d} to "
          f"{d.FILED.max():%Y-%m-%d}.\nThe 24-month answers match Phase 2 for every one.\n")
    print("Raised again (95% range). 2023 is January to September only.")
    print(f"{'first filed':12s}{'startups':>9s}  {'within 24 months':26s}{'within 36 months':26s}"
          f"{'added':>7s}   first raise in months 25-36, of those still waiting")
    groups = [(str(y), year == y) for y in range(2016, 2024)]
    groups += [("2016-2019", year <= 2019), ("2022-2023", year >= 2022)]
    for name, g in groups:
        x = d[g]
        a, b, n = x.R24.sum(), x.R36.sum(), len(x)
        print(f"{name:12s}{n:9,d}  {share(a, n):26s}{share(b, n):26s}{100 * (b - a) / n:+6.1f}   "
              f"{share(b - a, n - a)}")

    old, new = (d.loc[g, ["R24", "R36"]].to_numpy() for g in (year <= 2019, year >= 2022))

    def gaps(o, w):
        g24, g36 = o.mean(0) - w.mean(0)
        return g24, g36, 1 - g36 / g24

    rng = np.random.default_rng(0)
    draws = np.array([gaps(old[rng.integers(0, len(old), len(old))],
                           new[rng.integers(0, len(new), len(new))]) for _ in range(2000)])
    real = gaps(old, new)
    print("\nHow far 2022-2023 filers trail 2016-2019 filers:")
    for i, t in enumerate(("within 24 months", "within 36 months")):
        lo, hi = span(draws[:, i])
        print(f"  {t}: {100 * real[i]:.1f} points ({100 * lo:.1f} to {100 * hi:.1f})")
    lo, hi = span(draws[:, 2])
    print(f"  share of the gap closed by month 36: {real[2]:.0%} ({lo:.0%} to {hi:.0%})")
    print("ANSWER:", "mostly just later" if real[2] >= .5 else "less, not just later")


def ranges():
    M = models()
    d, X, y = p3.load(2022, 2023)
    y = y.to_numpy()
    P = {n: M[n].score(X) for n in NAMES}
    print("=== Shares that raised again (95% range) ===")
    k = round(len(y) * .10)
    print(f"all 2022-2023 test startups     {share(y.sum(), len(y))}  of {len(y):,}")
    for n in NAMES:
        hits = p3.top_hit_rate(y, P[n]) * len(y) * .10
        print(f"{n + ', its top 10%':32s}{share(round(hits), k)}  about {hits:.0f} of {k}")
    t = d[["FILED"]].assign(y=y, p=P["Basic model"], Q=pd.to_datetime(d.FILED).dt.to_period("Q"))
    top = t.sort_values("p", ascending=False).groupby("Q").head(10)
    print(f"{'basic model, top 10 per quarter':32s}{share(top.y.sum(), len(top))}  "
          f"{top.y.sum()} of {len(top)}")

    print("\n=== Ranking score on 2022-2023 (0.5 = coin flip), 2,000 re-draws ===")
    rng = np.random.default_rng(0)
    rows = [rng.integers(0, len(y), len(y)) for _ in range(2000)]
    for n in NAMES:
        lo, hi = span([auc(y[i], P[n][i]) for i in rows])
        print(f"{n:16s}{auc(y, P[n]):.3f} ({lo:.3f} to {hi:.3f})")

    print("\n=== Lead over the simple rule ===")
    for label, f in (("ranking score", auc), ("top-10% share", p3.top_hit_rate)):
        r = compare(y, P, draws=2000, metric=f)
        print(f"{label}: basic {r['Basic lead']}, stronger {r['Stronger lead']}")

    a = pd.read_csv(DATA / "first_time_filers.csv", dtype=str)
    r = a.RAISED_AGAIN.astype(int)
    print("\n=== Raised again within 24 months, by year of first filing ===")
    for yr, g in r.groupby(a.FILED.str[:4]):
        print(f"{yr}  {share(g.sum(), len(g))}  of {len(g):,}")
    print(f"all   {share(r.sum(), len(r))}  of {len(r):,}")


def small():
    M = models()
    d, X, y = p3.load(2022, 2023)
    d24, X24, y24 = m6.load(2024, 2024)
    tests = {"2022-2023": (d, X, y.to_numpy()),
             "2024 Jan-Sep": (d24, m6.columns(X24, []), y24.to_numpy())}
    lead = {}
    for when, (dd, XX, yy) in tests.items():
        P = {n: M[n].score(XX) for n in NAMES}
        size = p2.money(dd.TOTALAMOUNTSOLD).to_numpy()
        q = pd.to_datetime(dd.FILED).dt.to_period("Q").to_numpy()
        for name, g in (("under $2M", size < SMALL), ("$2M or more", size >= SMALL)):
            Pg, yg = {n: P[n][g] for n in NAMES}, yy[g]
            r = compare(yg, Pg, draws=2000)
            t = compare(yg, Pg, draws=2000, metric=p3.top_hit_rate)
            print(f"=== First raise {name}, {when}: {len(yg):,} startups, "
                  f"{yg.mean():.1%} raised again ===")
            print(f"  ranking score  rule {r['Simple rule']}, basic {r['Basic model']}; "
                  f"basic lead {r['Basic lead']}")
            print(f"  top 10% share  rule {t['Simple rule']:.1%}, basic {t['Basic model']:.1%}; "
                  f"basic lead {t['Basic lead']}")
            top = (pd.DataFrame({"y": yg, "p": Pg["Basic model"], "q": q[g]})
                   .sort_values("p", ascending=False, kind="stable").groupby("q").head(10))
            print(f"  basic model's top 10 per quarter: {top.y.sum()} of {len(top)}, "
                  f"{share(top.y.sum(), len(top))}")
            lead[when, name] = r["Basic lead"]
    main_low = float(lead["2022-2023", "under $2M"].split("(")[1].split(" to ")[0])
    fresh = float(lead["2024 Jan-Sep", "under $2M"].split()[0])
    ok = main_low > 0 and fresh > 0
    print(f"\nTest 1, 2022-2023 range above zero: {'PASS' if main_low > 0 else 'FAIL'} "
          f"(low end {main_low:+.3f})")
    print(f"Test 2, ahead on 2024: {'PASS' if fresh > 0 else 'FAIL'} ({fresh:+.3f})")
    print("DECISION:", "make the reading list from first raises under $2M" if ok
          else "keep the current list")
    if not ok:
        LIST.unlink(missing_ok=True)
        return
    s = pd.read_csv(DATA / "phase5_scores.csv", dtype=str, keep_default_na=False)
    s = s.rename(columns={"RANK": "RANK_OF_ALL"})
    s = s[p2.money(s.TOTALAMOUNTSOLD) < SMALL].reset_index(drop=True)
    s.insert(0, "RANK", np.arange(1, len(s) + 1))
    s.to_csv(LIST, index=False)
    print(f"\nNew list: top 10 of {len(s)} first-time filers, July-September 2026, under $2M")
    print(s.head(10)[["RANK", "RANK_OF_ALL", "ENTITYNAME", "STATEORCOUNTRY", "FILED",
                      "TOTALAMOUNTSOLD", "TOTALNUMBERALREADYINVESTED"]].to_string(index=False))
    v = s.SCORE.astype(float)
    print(f"scores: 1st {v[0]:.3f}, 10th {v[9]:.3f}, 11th {v[10]:.3f}, middle {v.median():.3f}")


def funding():
    f = pd.read_csv(FUNDING, comment="#")
    w = pd.read_csv(WINDOWS, parse_dates=["FILED"])
    g = w.groupby(w.FILED.dt.year)
    t = f.set_index("year").join(pd.DataFrame({
        "raised again, 24 mo %": (g.R24.mean() * 100).round(1),
        "raised again, 36 mo %": (g.R36.mean() * 100).round(1)}))
    print("US venture funding, NVCA 2025 Yearbook page 12 (data provided by PitchBook).")
    print("Raise-again rates are by year of FIRST filing; 2023 is January to September.")
    print("Context only: this doesn't show that funding caused the drop.\n")
    print(t.to_string(na_rep="-"))


if __name__ == "__main__":
    {"windows": windows, "ranges": ranges, "small": small, "funding": funding}[sys.argv[1]]()
