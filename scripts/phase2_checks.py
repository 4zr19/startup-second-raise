"""Phase 2 sanity checks on the saved dataset.  Usage: python scripts/phase2_checks.py"""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

import formd
import phase2_data as p2


def names(q):
    df = formd.load_quarter(q)
    return df[["CIK", "ENTITYNAME", "STATEORCOUNTRY", "FILED", "SUBMISSIONTYPE", "FIRST_SALE",
               "TOTALAMOUNTSOLD", "ISBUSINESSCOMBINATIONTRANS", "ACCESSIONNUMBER", "FILE_NUM"]]


def plain(col):
    """MyCo, Inc. -> MYCO, so small spelling differences don't matter."""
    s = col.str.upper().str.replace(r"[^A-Z0-9 ]", "", regex=True)
    return s.str.replace(r"\b(INC|LLC|CORP|CORPORATION|CO|COMPANY|LTD|INCORPORATED|PBC|THE)\b",
                         "", regex=True).str.replace(" ", "")


def main():
    pd.set_option("display.width", 220, "display.max_colwidth", 34)
    d = pd.read_csv(formd.RAW.parent / "first_time_filers.csv",
                    dtype={"CIK": str}, parse_dates=["FILED", "FIRST_SALE", "NEXT_FILED",
                                                     "NEXT_FIRST_SALE"], keep_default_na=False,
                    na_values={"FIRST_SALE": [""], "NEXT_FILED": [""], "NEXT_FIRST_SALE": [""]})
    with ProcessPoolExecutor(max_workers=3) as pool:
        f = pd.concat(pool.map(names, formd.quarters("2011q1", "2025q4")), ignore_index=True)

    print("=== A. Dataset ===")
    yr = pd.to_numeric(d.YEAROFINC_VALUE_ENTERED, errors="coerce")
    print(f"rows {len(d):,} | repeated companies {d.CIK.duplicated().sum()} | founded before 2011: "
          f"{(yr < 2011).sum()} | first sale after filing date: {(d.FIRST_SALE > d.FILED).sum()} | "
          f"no first-sale date: {d.FIRST_SALE.isna().sum()}")
    sold = pd.to_numeric(d.TOTALAMOUNTSOLD)
    print("amount sold, percentiles:", {k: f"${v:,.0f}" for k, v in
          sold.quantile([.01, .25, .5, .75, .99, 1]).items()})

    print("\n=== B. Is the 2022-2023 drop real? Rate by half-year and by waiting time ===")
    half = d.FILED.dt.year.astype(str) + " H" + ((d.FILED.dt.month > 6) + 1).astype(str)
    wait = (d.NEXT_FILED - d.FILED).dt.days
    t = pd.DataFrame({"filers": d.groupby(half).size(),
                      "within_6mo_%": (wait <= 182).groupby(half).mean() * 100,
                      "within_12mo_%": (wait <= 365).groupby(half).mean() * 100,
                      "within_24mo_%": d.RAISED_AGAIN.groupby(half).mean() * 100})
    print(t.round(1).to_string())
    print("all new notices per quarter, 2023 Q4 to 2025 Q4 (a gap would break the answers):")
    print(f[f.SUBMISSIONTYPE == "D"].groupby(f.FILED.dt.to_period("Q")).size().tail(9).to_dict())

    print("\n=== C. Same name and state under a different SEC number ===")
    f["KEY"] = plain(f.ENTITYNAME) + "|" + f.STATEORCOUNTRY
    d["KEY"] = plain(d.ENTITYNAME) + "|" + d.STATEORCOUNTRY
    m = d[["CIK", "KEY", "FILED", "RAISED_AGAIN"]].merge(f, on="KEY", suffixes=("", "_X"))
    m = m[m.CIK != m.CIK_X]
    before = m[m.FILED_X < m.FILED]
    after = m[(m.SUBMISSIONTYPE == "D") & (m.FIRST_SALE > m.FILED) & (m.RAISED_AGAIN == 0)
              & (p2.money(m.TOTALAMOUNTSOLD) > 0) & (m.ISBUSINESSCOMBINATIONTRANS != "true")
              & (m.FILED_X <= m.FILED + pd.DateOffset(months=24))]
    print(f"possibly not first-time: {before.CIK.nunique()} ({before.CIK.nunique() / len(d):.1%}) | "
          f"possibly missed later raise: {after.CIK.nunique()} ({after.CIK.nunique() / len(d):.1%})")

    print("\n=== D. 10 random companies marked 'raised again' ===")
    hit = d[d.RAISED_AGAIN == 1].merge(
        f[["ACCESSIONNUMBER", "ENTITYNAME", "TOTALAMOUNTSOLD"]].add_prefix("N_"),
        left_on="NEXT_ACCESSION", right_on="N_ACCESSIONNUMBER")
    print(hit.sample(10, random_state=5)[["ENTITYNAME", "FILED", "TOTALAMOUNTSOLD", "N_ENTITYNAME",
          "NEXT_FIRST_SALE", "NEXT_FILED", "N_TOTALAMOUNTSOLD"]].to_string(index=False))

    print("\n=== E. 8 random companies marked 'no', with later filings if any ===")
    no = d[d.RAISED_AGAIN == 0]
    for _, r in no.sample(8, random_state=5).iterrows():
        x = f[(f.CIK == r.CIK) & (f.ACCESSIONNUMBER != r.ACCESSIONNUMBER)].sort_values("FILED")
        later = "; ".join(f"{a} filed {b:%Y-%m-%d}, sale {c:%Y-%m-%d}" if pd.notna(c) else
                          f"{a} filed {b:%Y-%m-%d}, no sale yet"
                          for a, b, c in zip(x.SUBMISSIONTYPE, x.FILED, x.FIRST_SALE))
        print(f"{r.ENTITYNAME[:34]:34s} first {r.FILED:%Y-%m-%d} -> {later or 'nothing'}")

    late = f.merge(no[["CIK", "FILED"]], on="CIK", suffixes=("", "_1"))
    late = late[(late.SUBMISSIONTYPE == "D") & (late.FILED > late.FILED_1 + pd.DateOffset(months=24))]
    print(f"\n'No' companies that filed a new notice after the 24 months: {late.CIK.nunique():,} "
          f"({late.CIK.nunique() / len(no):.1%} of the 'no' group)")


if __name__ == "__main__":
    main()
