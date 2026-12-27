"""Phase 2: first-time tech startup filers, and whether each raised again.

Full build:  python scripts/phase2_data.py
Trial:       python scripts/phase2_data.py --trial   (2019 Q1 only, saves nothing)

Rules
  First-time    = no earlier Form D or amendment naming this company number (CIK)
                  in any file since 2011, in any industry, also as co-issuer.
  Raised again  = a later NEW notice (not an amendment, not a merger), filed within
                  24 months of the first, for more than $0, whose first sale
                  came after the first notice was filed.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

import formd

FACTS = ["ENTITYNAME", "CIK", "ACCESSIONNUMBER", "FILED", "STATEORCOUNTRY",
         "JURISDICTIONOFINC", "ENTITYTYPE", "YEAROFINC_TIMESPAN_CHOICE",
         "YEAROFINC_VALUE_ENTERED", "INDUSTRYGROUPTYPE", "REVENUERANGE",
         "FEDERALEXEMPTIONS_ITEMS_LIST", "FIRST_SALE", "MORETHANONEYEAR",
         "ISEQUITYTYPE", "ISDEBTTYPE", "ISOPTIONTOACQUIRETYPE",
         "MINIMUMINVESTMENTACCEPTED", "TOTALOFFERINGAMOUNT", "TOTALAMOUNTSOLD",
         "HASNONACCREDITEDINVESTORS", "TOTALNUMBERALREADYINVESTED",
         "SALESCOMM_DOLLARAMOUNT", "FINDERSFEE_DOLLARAMOUNT"]


def money(col):
    return pd.to_numeric(col, errors="coerce").fillna(0)


def is_vehicle(df):
    """Names that are clearly one-off investment vehicles."""
    name = df.ENTITYNAME
    fundish = name.str.contains(r"\b(?:FUND|SERIES|INVESTORS?|CO-?INVEST\w*)\b",
                                case=False, regex=True)
    return (name.str.contains(r"\bSPV\b", case=False, regex=True)
            | (fundish & (df.ENTITYTYPE == "Limited Liability Company")))


def first_time_filers(filings, links, start, end):
    """Returns (first-time filers, funnel of counts). One row per company."""
    order = (links.merge(filings[["ACCESSIONNUMBER", "FILED"]], on="ACCESSIONNUMBER")
                  .sort_values(["FILED", "ACCESSIONNUMBER"]))
    earliest = order.drop_duplicates("CIK").set_index("CIK").ACCESSIONNUMBER
    c = formd.tech_startups(filings)
    c = c[c.FILED.between(start, end)]
    c = c.sort_values(["FILED", "ACCESSIONNUMBER"])
    funnel = [("Tech startup notices", len(c)),
              ("One per company", c.CIK.nunique())]
    c = c[c.CIK.map(earliest) == c.ACCESSIONNUMBER]
    funnel.append(("First-ever Form D filing", len(c)))
    c = c[money(c.TOTALAMOUNTSOLD) > 0]
    funnel.append(("Had raised more than $0", len(c)))
    c = c[~is_vehicle(c)]
    funnel.append(("Not an investment vehicle", len(c)))
    # The SEC gives an industry (SIC) code to companies registered with it, such as
    # listed companies that merged with a new shell and so look young.
    c = c[c.SIC_CODE.str.strip() == ""]
    funnel.append(("Not already SEC-registered", len(c)))
    return c, funnel


def later_filings(first, filings, links, months=24):
    """Everything each company filed after its first notice, within 24 months (or as many as asked)."""
    later = links.merge(first[["CIK", "ACCESSIONNUMBER", "FILED"]], on="CIK",
                        suffixes=("", "_1ST"))
    later = later.rename(columns={"FILED": "FILED_1ST"})
    later = later[later.ACCESSIONNUMBER != later.ACCESSIONNUMBER_1ST]
    later = later.merge(filings.drop(columns="CIK"), on="ACCESSIONNUMBER")
    return later[(later.FILED >= later.FILED_1ST)
                 & (later.FILED <= later.FILED_1ST + pd.DateOffset(months=months))]


def separate_raises(later):
    return later[(later.SUBMISSIONTYPE == "D")
                 & (later.ISBUSINESSCOMBINATIONTRANS != "true")
                 & (money(later.TOTALAMOUNTSOLD) > 0)
                 & (later.FIRST_SALE > later.FILED_1ST)]


def label(first, filings, links):
    """Add RAISED_AGAIN (1 or 0) and which later notice proves it."""
    nxt = (separate_raises(later_filings(first, filings, links))
           .sort_values(["FILED", "ACCESSIONNUMBER"]).drop_duplicates("CIK")
           .set_index("CIK"))
    out = first[FACTS].copy()
    out["RAISED_AGAIN"] = out.CIK.isin(nxt.index).astype(int)
    for new, old in [("NEXT_ACCESSION", "ACCESSIONNUMBER"), ("NEXT_FILED", "FILED"),
                     ("NEXT_FIRST_SALE", "FIRST_SALE")]:
        out[new] = nxt[old].reindex(out.CIK).to_numpy()
    out["SOURCE"] = [f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{a.replace('-', '')}/"
                     for c, a in zip(out.CIK, out.ACCESSIONNUMBER)]
    return out


def load_one(q):
    return formd.load_quarter(q), formd.issuer_links(q)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trial", action="store_true")
    trial = ap.parse_args().trial
    qs = formd.quarters(*(("2019q1", "2021q1") if trial else ("2011q1", "2025q4")))
    start, end = (("2019-01-01", "2019-03-31") if trial else ("2016-01-01", "2023-12-31"))
    missing = [q for q in qs if formd.zip_path(q) is None]
    if missing:
        raise SystemExit(f"Stopping: {len(missing)} files are missing: {' '.join(missing)}")
    if trial:
        print("*** TRIAL: no history before 2019, so 'first-time' is NOT reliable here ***")

    with ProcessPoolExecutor(max_workers=4) as pool:
        filings, links = zip(*pool.map(load_one, qs))
    filings = pd.concat(filings, ignore_index=True)
    links = pd.concat(links, ignore_index=True)

    print("\n=== File checks ===")
    dup = filings.ACCESSIONNUMBER.duplicated()
    in_q = (filings.FILED.dt.year.astype(str) + "q"
            + filings.FILED.dt.quarter.astype(str)) == filings.QUARTER
    print(f"filings: {len(filings):,} in {len(qs)} files | repeated: {dup.sum()} | "
          f"dated outside their file's quarter: {(~in_q).sum()} | unreadable sale dates: "
          f"{(filings.FIRST_SALE.isna() & (filings.SALE_DATE != '')).sum()}")
    filings = filings[~dup]
    links = links.drop_duplicates()

    first, funnel = first_time_filers(filings, links, start, end)
    print("\n=== From notices to first-time filers ===")
    for step, n in funnel:
        print(f"{step:28s}{n:7,d}")

    data = label(first, filings, links)
    print("\n=== Raised again within 24 months, by year of first notice ===")
    by = data.groupby(data.FILED.dt.year).RAISED_AGAIN.agg(["size", "sum", "mean"])
    by.loc["Total"] = [len(data), data.RAISED_AGAIN.sum(), data.RAISED_AGAIN.mean()]
    by.columns = ["first_time_filers", "raised_again", "rate_%"]
    by["rate_%"] = (by["rate_%"] * 100).round(1)
    print(by.astype({"first_time_filers": int, "raised_again": int}).to_string())

    later = later_filings(first, filings, links)
    d = later[later.SUBMISSIONTYPE == "D"]
    sep = separate_raises(later)
    n = len(first)
    print("\n=== What if we had counted differently? ===")
    for text, x in [
        ("Any later filing, amendments included (wrong)", later),
        ("Any later new notice", d),
        ("Our rule: separate raise", sep),
        ("Stricter: sale 90+ days after first notice",
         sep[sep.FIRST_SALE >= sep.FILED_1ST + pd.Timedelta(days=90)])]:
        print(f"{text:48s}{x.CIK.nunique():6,d}  {x.CIK.nunique() / n:6.1%}")

    if not trial:
        out = formd.RAW.parent / "first_time_filers.csv"
        data.to_csv(out, index=False)
        print(f"\nSaved {len(data):,} companies to {out.relative_to(out.parent.parent)}")
    return data, filings, links


if __name__ == "__main__":
    main()
