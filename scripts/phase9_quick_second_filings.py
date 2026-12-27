"""Phase 9 (added later): are quick second filings really part of the same round?
Usage: python scripts/phase9_quick_second_filings.py

The models are exactly those locked in Phase 3. Only the yes/no answers change.

  Original   raised again = a separate later notice within 24 months (the Phase 2 rule)
  Method 1   leave out every startup whose first later raise was filed within 90 days.
             Less fair: it removes only startups that raised again.
  Method 2   MAIN CHECK. Keep every startup, but ignore later notices filed within 90 days.
             It counts only if another was filed after day 90 and within 24 months.

Rule set before running: the main finding changes if, under Method 2 on 2022-2023,
  (1) the basic model's lead over the simple rule in ranking score has a 95% range that
      reaches zero, or (2) the share of its top 10% that raised again no longer rounds to
      3 in 10 (below 25% or 35% and above).
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import formd
import phase2_data as p2
import phase3_model as p3
import phase6_model as m6
from phase4_results import NAMES, auc, compare, models
from phase8_more_checks import SMALL, share, span

OUT = formd.RAW.parent / "phase9_answers.csv"
DAYS, DRAWS = 90, 2000


def answers():
    """For every startup: days until its first later raise, and whether it raised after day 90."""
    d = pd.read_csv(formd.RAW.parent / "phase6_filers.csv", dtype=str, keep_default_na=False)
    d["FILED"] = pd.to_datetime(d.FILED)
    with ProcessPoolExecutor(max_workers=4) as pool:
        filings, links = zip(*pool.map(p2.load_one, formd.quarters("2016q1", "2026q3")))
    found = p2.separate_raises(p2.later_filings(
        d[["CIK", "ACCESSIONNUMBER", "FILED"]], pd.concat(filings, ignore_index=True),
        pd.concat(links, ignore_index=True)))
    wait = (found.FILED - found.FILED_1ST).dt.days
    out = d[["CIK", "ACCESSIONNUMBER", "FILED"]].copy()
    out["ORIGINAL"] = out.CIK.isin(found.CIK).astype(int)
    out["FIRST_WAIT"] = out.CIK.map(wait.groupby(found.CIK).min())
    out["AFTER_90"] = out.CIK.isin(found.CIK[wait > DAYS]).astype(int)
    assert (out.ORIGINAL == d.RAISED_AGAIN.astype(int)).all(), "answers don't match Phase 2"
    out.to_csv(OUT, index=False)
    return out


def column(job):
    """All the numbers for one way of counting, in one group of startups."""
    P, keep, y, quarter, small = job
    y, Q = y[keep], {n: P[n][keep] for n in NAMES}
    k = round(len(y) * .10)
    col = {"startups": f"{len(y):,}", "raised again": f"{y.sum():,}", "overall rate": share(y.sum(), len(y))}
    for n in NAMES:
        hits = round(p3.top_hit_rate(y, Q[n]) * len(y) * .10)
        col[f"{n}, top 10%"] = f"{share(hits, k)}, {hits} of {k}"
    rng = np.random.default_rng(0)
    rows = [rng.integers(0, len(y), len(y)) for _ in range(DRAWS)]
    for n in NAMES:
        lo, hi = span([auc(y[i], Q[n][i]) for i in rows])
        col[f"{n}, ranking score"] = f"{auc(y, Q[n]):.3f} ({lo:.3f} to {hi:.3f})"
    r = compare(y, Q, draws=DRAWS)
    s = compare(y, Q, draws=DRAWS, metric=p3.top_hit_rate)
    col["Basic lead, ranking"], col["Stronger lead, ranking"] = r["Basic lead"], r["Stronger lead"]
    col["Basic lead, top 10%"] = s["Basic lead"]
    quarter = quarter[keep]
    small = small[keep]
    for label, g in (("Top 10 per quarter", np.ones(len(y), bool)), ("Same, under $2M", small)):
        top = (pd.DataFrame({"y": y[g], "p": Q["Basic model"][g], "q": quarter[g]})
               .sort_values("p", ascending=False, kind="stable").groupby("q").head(10))
        col[label] = f"{share(top.y.sum(), len(top))}, {top.y.sum()} of {len(top)}"
    return col, float(r["Basic lead"].split("(")[1].split(" to ")[0]), p3.top_hit_rate(y, Q["Basic model"])


def main():
    a = answers()
    year = a.FILED.dt.year
    print("=== How soon was the next raise filed, among startups that raised again? ===")
    print(f"{'first filed':20s}{'raised again':>13s}{'30 days or less':>18s}{'60 or less':>15s}{'90 or less':>15s}"
          f"   of the 90-day group, also filed after day 90")
    for name, g in (("2016-2023, all", year <= 2023), ("2016-2019 (learning)", year <= 2019),
                    ("2022-2023 (test)", year.between(2022, 2023)), ("2024, Jan-Sep", year == 2024)):
        x = a[g & (a.ORIGINAL == 1)]
        cells = [f"{(x.FIRST_WAIT <= n).sum():,} ({(x.FIRST_WAIT <= n).mean():.1%})" for n in (30, 60, 90)]
        quick = x[x.FIRST_WAIT <= DAYS]
        print(f"{name:20s}{len(x):13,d}{cells[0]:>18s}{cells[1]:>15s}{cells[2]:>15s}   "
              f"{quick.AFTER_90.sum()} of {len(quick)}")

    M = models()
    d, X, _ = p3.load(2022, 2023)
    d24, X24, _ = m6.load(2024, 2024)
    sets = {"2022-2023": (d, X), "2024, January to September": (d24, m6.columns(X24, []))}
    by_id = a.set_index("ACCESSIONNUMBER")
    verdict = None
    for when, (dd, XX) in sets.items():
        P = {n: M[n].score(XX) for n in NAMES}
        t = by_id.loc[dd.ACCESSIONNUMBER]
        everyone = np.ones(len(t), bool)
        ways = {"Original": (everyone, t.ORIGINAL.to_numpy()),
                "Method 1 (less fair)": (~(t.FIRST_WAIT <= DAYS).to_numpy(), t.ORIGINAL.to_numpy()),
                "Method 2 (main check)": (everyone, t.AFTER_90.to_numpy())}
        quarter = pd.to_datetime(dd.FILED).dt.to_period("Q").astype(str).to_numpy()
        small = (p2.money(dd.TOTALAMOUNTSOLD) < SMALL).to_numpy()
        with ProcessPoolExecutor(max_workers=3) as pool:
            done = list(pool.map(column, [(P, keep, y, quarter, small) for keep, y in ways.values()]))
        table = {way: r[0] for way, r in zip(ways, done)}
        if when == "2022-2023":
            verdict = done[-1][1:]
        print(f"\n=== First filed in {when} (95% ranges in brackets) ===")
        print(f"{'':32s}" + "".join(f"{w:34s}" for w in table))
        for row in table["Original"]:
            print(f"{row:32s}" + "".join(f"{table[w][row]:34s}" for w in table))
    low, rate = verdict
    print(f"\nTest 1, lead still clear of zero: {'PASS' if low > 0 else 'FAIL'} (low end {low:+.3f})")
    print(f"Test 2, still about 3 in 10: {'PASS' if .25 <= rate < .35 else 'FAIL'} ({rate:.1%})")
    print("MAIN FINDING:", "unchanged" if low > 0 and .25 <= rate < .35 else "CHANGED")


if __name__ == "__main__":
    main()
