"""Phase 7, step 1: how many of our startups had a government research grant, or had
joined Y Combinator, before their first Form D?  Usage: python scripts/phase7_coverage.py

Bar set before counting: the two lists together must cover at least 5% of our startups.

Matching: the company name must be the same once endings such as Inc. are dropped.
  Grants also need the same state, and must be dated before the filing.
  Y Combinator also needs a batch that began before the filing, up to 5 years earlier.
Raise-again rates are shown for 2016-2021 only, the years used for learning.
"""
import json
import re

import pandas as pd

import formd

DATA = formd.RAW.parent
BAR = 0.05
ENDINGS = {"INC", "INCORPORATED", "CORP", "CORPORATION", "LLC", "LTD", "LIMITED", "CO",
           "COMPANY", "PBC", "LP"}
# Only for the looser follow-up check: "Acme Labs" and "Acme AI" both become "Acme".
GENERIC = {"LABS", "LAB", "TECHNOLOGIES", "TECHNOLOGY", "TECH", "AI", "SYSTEMS", "SOFTWARE",
           "HOLDINGS", "GROUP", "SOLUTIONS", "HQ", "APP", "IO", "USA", "US", "PLATFORM"}
STATES = dict(p.split(":") for p in (
    "ALABAMA:AL,ALASKA:AK,ARIZONA:AZ,ARKANSAS:AR,CALIFORNIA:CA,COLORADO:CO,CONNECTICUT:CT,"
    "DELAWARE:DE,DISTRICT OF COLUMBIA:DC,FLORIDA:FL,GEORGIA:GA,HAWAII:HI,IDAHO:ID,ILLINOIS:IL,"
    "INDIANA:IN,IOWA:IA,KANSAS:KS,KENTUCKY:KY,LOUISIANA:LA,MAINE:ME,MARYLAND:MD,"
    "MASSACHUSETTS:MA,MICHIGAN:MI,MINNESOTA:MN,MISSISSIPPI:MS,MISSOURI:MO,MONTANA:MT,"
    "NEBRASKA:NE,NEVADA:NV,NEW HAMPSHIRE:NH,NEW JERSEY:NJ,NEW MEXICO:NM,NEW YORK:NY,"
    "NORTH CAROLINA:NC,NORTH DAKOTA:ND,OHIO:OH,OKLAHOMA:OK,OREGON:OR,PENNSYLVANIA:PA,"
    "RHODE ISLAND:RI,SOUTH CAROLINA:SC,SOUTH DAKOTA:SD,TENNESSEE:TN,TEXAS:TX,UTAH:UT,"
    "VERMONT:VT,VIRGINIA:VA,WASHINGTON:WA,WEST VIRGINIA:WV,WISCONSIN:WI,WYOMING:WY").split(","))
BATCH_START = {"Winter": "01-01", "Spring": "04-01", "Summer": "06-01", "Fall": "09-01"}


def core(name, extra=frozenset()):
    """'The Acme Labs, Inc.' -> 'ACMELABS'"""
    w = re.sub(r"[^A-Z0-9 ]", " ", re.sub(r"['.]", "", name.upper())).split()
    if len(w) > 1 and w[0] == "THE":
        w = w[1:]
    while len(w) > 1 and w[-1] in ENDINGS | extra:
        w.pop()
    return "".join(w)


def startups(extra=frozenset()):
    d = pd.read_csv(DATA / "phase6_filers.csv", dtype=str, keep_default_na=False)
    d["FILED"] = pd.to_datetime(d.FILED)
    d["CORE"] = d.ENTITYNAME.map(lambda n: core(n, extra))
    return d


def grants(extra=frozenset()):
    g = pd.read_csv(DATA / "extra" / "sbir" / "awards_companies_only.csv", dtype=str,
                    keep_default_na=False)
    day = pd.to_datetime(g["Proposal Award Date"], format="mixed", errors="coerce")
    # With no exact date, treat the grant as known only once its award year is over.
    year_over = pd.to_datetime((g["Award Year"].astype(int) + 1).astype(str) + "-01-01")
    return pd.DataFrame({"CORE": g.Company.map(lambda n: core(n, extra)),
                         "STATE": g.State.str.upper().map(lambda s: STATES.get(s, s)),
                         "KNOWN": day.fillna(year_over)})


def yc(extra=frozenset()):
    rows = []
    for c in json.loads((DATA / "extra" / "yc" / "companies_all.json").read_text("utf-8")):
        season, _, year = c["batch"].partition(" ")
        if season in BATCH_START:
            for n in {core(n, extra) for n in [c["name"], *(c["former_names"] or [])]} - {""}:
                rows.append((n, pd.Timestamp(f"{year}-{BATCH_START[season]}")))
    return pd.DataFrame(rows, columns=["CORE", "KNOWN"])


def matched(d, other, keys, max_years=None):
    m = d[["CIK", "FILED", *keys]].merge(other, on=keys)
    m = m[m.KNOWN < m.FILED]
    if max_years:
        m = m[m.KNOWN >= m.FILED - pd.DateOffset(years=max_years)]
    return d.CIK.isin(m.CIK)


def main():
    d, y = startups(), yc()
    d["STATE"] = d.STATEORCOUNTRY
    d["grant"] = matched(d, grants(), ["CORE", "STATE"])
    d["yc"] = matched(d, y, ["CORE"], 5)
    d["either"] = d.grant | d.yc
    year = d.FILED.dt.year

    print(f"Startups: {len(d):,}. Share matched, by year of first filing:")
    t = d.groupby(year)[["grant", "yc", "either"]].mean().mul(100).round(1)
    t.insert(0, "startups", d.groupby(year).size())
    t.loc["all"] = [len(d), *d[["grant", "yc", "either"]].mean().mul(100).round(1)]
    print(t.astype({"startups": int}).to_string())
    share = d.either.mean()
    print(f"\nBar: {BAR:.0%}. Covered: {share:.1%}. {'PASS' if share >= BAR else 'FAIL'}")

    # A same-named company in a batch 6+ years AFTER the filing is almost surely a
    # different company, so this shows how often names match by accident.
    m = d[["CIK", "FILED", "CORE"]].merge(y, on="CORE")
    gap = (m.KNOWN - m.FILED).dt.days / 365.25
    late = d.FILED < y.KNOWN.max() - pd.DateOffset(years=9)
    wrong = m[(gap >= 6) & (gap < 9) & m.CIK.isin(d.CIK[late])].CIK.nunique()
    print(f"Accidental name matches with Y Combinator, in a 3-year window: {wrong} of "
          f"{late.sum():,} startups ({wrong / late.sum():.2%})")

    old = d[year <= 2021].assign(r=lambda x: x.RAISED_AGAIN.astype(int))
    print("\nRaised again, 2016-2021 only:")
    for c, name in (("grant", "Had a grant"), ("yc", "Y Combinator"), ("either", "Either")):
        a, b = old.r[old[c]], old.r[~old[c]]
        se = (a.var() / len(a) + b.var() / len(b)) ** .5
        diff = a.mean() - b.mean()
        print(f"  {name:13s}{a.mean():.1%} of {len(a):,}   others {b.mean():.1%} of {len(b):,}   "
              f"gap {100 * diff:+.1f} points ({100 * (diff - 1.96 * se):+.1f} to "
              f"{100 * (diff + 1.96 * se):+.1f})")

    print("\nFollow-up, looked at after the verdict:")
    r = old.r == 1
    for c, name in (("grant", "Had a grant"), ("yc", "Y Combinator"), ("either", "Either")):
        score = 0.5 + (old[c][r].mean() - old[c][~r].mean()) / 2
        print(f"  Ranking score using only this fact: {name:13s}{score:.3f}  (0.5 = coin flip)")
    x = startups(GENERIC)
    x["STATE"] = x.STATEORCOUNTRY
    loose = (matched(x, grants(GENERIC), ["CORE", "STATE"]) | matched(x, yc(GENERIC), ["CORE"], 5))
    learn = x.FILED.dt.year <= 2021
    raised = x.RAISED_AGAIN.astype(int)
    print(f"  Looser name matching (more accidental matches): covers {loose.mean():.1%}; 2016-2021 "
          f"raised again {raised[learn & loose].mean():.1%} vs {raised[learn & ~loose].mean():.1%}")

    for c in ("grant", "yc"):
        print(f"\nRandom {c} matches to judge by eye: "
              + "; ".join(d[d[c]].sample(12, random_state=1).ENTITYNAME))


if __name__ == "__main__":
    main()
