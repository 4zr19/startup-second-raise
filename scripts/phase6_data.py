"""Phase 6, step 1: add new facts, and build a fresh 2024 test group.
Usage: python scripts/phase6_data.py

New facts, all known on the filing date:
  people   how many directors and executives the form lists. Only the role boxes are
           read from the SEC's table of people. Names and addresses never are.
  form     boxes we hadn't used: broker involved, convertible securities, and so on
  market   how busy startup funding was just before the company filed
"""
import io
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import formd
import phase2_data as p2

DATA = formd.RAW.parent
OUT = DATA / "phase6_filers.csv"
ROLES = ["RELATIONSHIP_1", "RELATIONSHIP_2", "RELATIONSHIP_3"]
BLOCKS = {
    "people": ["people_listed", "directors", "outside_directors", "executives", "has_promoter"],
    "form": ["broker_listed", "sells_convertible", "sells_other", "pays_insiders"],
    "market": ["market_growth", "recent_raise_again_rate"]}
DAY = pd.Timedelta(days=1)


def extras(q):
    """New facts from one quarter: one row per filing."""
    with zipfile.ZipFile(formd.zip_path(q)) as z:
        def read(name, cols):
            m = next(n for n in z.namelist() if n.split("/")[-1].lower() == f"{name}.tsv".lower())
            return pd.read_csv(io.BytesIO(z.read(m)), sep="\t", dtype=str, quoting=3,
                               keep_default_na=False, usecols=["ACCESSIONNUMBER", *cols])
        people, brokers = read("RELATEDPERSONS", ROLES), read("RECIPIENTS", [])
        offer = read("OFFERING", ["ISSECURITYTOBEACQUIREDTYPE", "ISOTHERTYPE",
                                  "GROSSPROCEEDSUSED_DOLLARAMOUNT"])
    has = {r: (people[ROLES] == r).any(axis=1) for r in ("Director", "Executive Officer", "Promoter")}
    n = pd.DataFrame({
        "ACCESSIONNUMBER": people.ACCESSIONNUMBER, "people_listed": 1,
        "directors": has["Director"],
        # Directors who don't run the company are often there for investors.
        "outside_directors": has["Director"] & ~has["Executive Officer"],
        "executives": has["Executive Officer"], "has_promoter": has["Promoter"],
    }).groupby("ACCESSIONNUMBER").sum()
    n["has_promoter"] = n.has_promoter.clip(upper=1)
    out = offer.set_index("ACCESSIONNUMBER")
    out = pd.DataFrame({
        "broker_listed": out.index.isin(brokers.ACCESSIONNUMBER).astype(int),
        "sells_convertible": (out.ISSECURITYTOBEACQUIREDTYPE == "true").astype(int),
        "sells_other": (out.ISOTHERTYPE == "true").astype(int),
        "pays_insiders": (p2.money(out.GROSSPROCEEDSUSED_DOLLARAMOUNT) > 0).astype(int)}, out.index)
    return out.join(n).fillna(0).astype(int).reset_index()


def load_one(q):
    return *p2.load_one(q), extras(q)


def market(dates, notices, cohort):
    """Market facts for each filing date, using only what was already filed by then.

    notices  filing dates of all new tech startup notices
    cohort   first-time filers with FILED and NEXT_FILED (when they raised again)
    """
    filed = np.sort(pd.to_datetime(notices).to_numpy())

    def count(a, b):  # filings from day a up to, but not including, day b
        return np.searchsorted(filed, np.datetime64(b)) - np.searchsorted(filed, np.datetime64(a))

    start, wait = cohort.FILED, (cohort.NEXT_FILED - cohort.FILED).dt.days
    rows = {}
    for t in pd.unique(pd.Series(pd.to_datetime(dates))):
        t = pd.Timestamp(t)
        now = count(t - 90 * DAY, t)
        before = count(t - 455 * DAY, t - 365 * DAY)
        # Companies whose first 12 months were already over on day t.
        done = (start >= t - 730 * DAY) & (start < t - 365 * DAY)
        rows[t] = (np.log(now / before), (wait[done] <= 365).mean())
    return pd.DataFrame.from_dict(rows, orient="index", columns=BLOCKS["market"])


def main():
    with ProcessPoolExecutor(max_workers=4) as pool:
        filings, links, extra = zip(*pool.map(load_one, formd.quarters("2011q1", "2026q3")))
    filings, links, extra = (pd.concat(x, ignore_index=True) for x in (filings, links, extra))

    first, _ = p2.first_time_filers(filings, links, "2014-01-01", "2024-09-30")
    d = p2.label(first, filings, links)
    old = pd.read_csv(DATA / "first_time_filers.csv", dtype=str, keep_default_na=False)
    same = d[d.FILED.between("2016-01-01", "2023-12-31")]
    assert same.ACCESSIONNUMBER.tolist() == old.ACCESSIONNUMBER.tolist()
    assert same.RAISED_AGAIN.astype(str).tolist() == old.RAISED_AGAIN.tolist()
    print(f"Phase 2 companies and answers reproduced exactly: {len(old):,}")

    m = market(d.FILED[d.FILED >= "2016-01-01"], formd.tech_startups(filings).FILED, d)
    d = d[d.FILED >= "2016-01-01"]
    d = d.merge(extra, on="ACCESSIONNUMBER", validate="1:1", how="left")
    d = d.join(m, on="FILED")
    new = sum(BLOCKS.values(), [])
    assert d[new].notna().all().all(), "a new fact is missing"
    d.to_csv(OUT, index=False)

    year = d.FILED.dt.year
    print(f"\nFresh test group, January to September 2024: {(year == 2024).sum():,} startups")
    print("(their answers stay hidden until the test)")
    print("\nNew facts, average by year:")
    print(d.groupby(year)[new].mean().round(2).T.to_string())
    old_years = d[year <= 2021]
    print("\nRaise-again rate by number of outside directors, 2016-2021 only:")
    g = old_years.groupby(old_years.outside_directors.clip(upper=4)).RAISED_AGAIN
    print(g.agg(["size", "mean"]).round(3).to_string())


if __name__ == "__main__":
    main()
