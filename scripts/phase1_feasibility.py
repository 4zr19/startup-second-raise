"""Phase 1: what is in Form D, how many tech startups remain, and can we
see a later raise?   Usage: python scripts/phase1_feasibility.py"""
import pandas as pd

import formd

PANEL = ["2019q1", "2019q2", "2019q3", "2019q4", "2020q1", "2020q2", "2020q3",
         "2020q4", "2021q1"]
pd.set_option("display.width", 160, "display.max_columns", 30)


def title(t):
    print(f"\n=== {t} ===")


df = formd.load(PANEL + ["2026q3"])

title("1. Filings per quarter")
print(df.groupby("QUARTER").agg(
    filings=("ACCESSIONNUMBER", "size"),
    new_notices=("SUBMISSIONTYPE", lambda s: (s == "D").sum()),
    amendments=("SUBMISSIONTYPE", lambda s: (s == "D/A").sum()),
    first_filed=("FILED", "min"), last_filed=("FILED", "max")).to_string())
print("Duplicate filing numbers:", df.ACCESSIONNUMBER.duplicated().sum(),
      "| test filings:", (df.TESTORLIVE != "LIVE").sum(),
      "| form type and amendment box disagree:",
      ((df.SUBMISSIONTYPE == "D/A") != (df.ISAMENDMENT == "true")).sum())

title("2. The filter, step by step (all 10 quarters)")
keep = pd.Series(True, index=df.index)
rows = [("All filings", keep.copy())]
for label, mask in formd.filter_steps(df):
    keep = keep & mask
    rows.append((label, keep.copy()))
funnel = pd.DataFrame({
    "step": [r[0] for r in rows],
    "2019q1": [(r[1] & (df.QUARTER == "2019q1")).sum() for r in rows],
    "2026q3": [(r[1] & (df.QUARTER == "2026q3")).sum() for r in rows],
    "all_10": [r[1].sum() for r in rows]})
print(funnel.to_string(index=False))

s = df[keep]
title("3. Tech startups left, per quarter")
print(s.groupby("QUARTER").agg(filings=("CIK", "size"),
                               companies=("CIK", "nunique")).to_string())

title("4. What tech startups tell us on the form")
for c in ["INDUSTRYGROUPTYPE", "ENTITYTYPE", "REVENUERANGE"]:
    print((s[c].replace("", "(blank)").value_counts(normalize=True) * 100)
          .round(1).to_string(), "\n")
print("States (top 6, %):", (s.STATEORCOUNTRY.value_counts(normalize=True) * 100)
      .round(1).head(6).to_dict())
num = s[["TOTALAMOUNTSOLD", "TOTALNUMBERALREADYINVESTED"]].apply(
    pd.to_numeric, errors="coerce")
print(num.describe(percentiles=[.25, .5, .75]).round(0)
      .drop(index=["mean", "std"]).map("{:,.0f}".format).to_string())
print("Offering size 'Indefinite':", (s.TOTALOFFERINGAMOUNT == "Indefinite").sum(),
      "| first sale not yet happened:", (s.YETTOOCCUR == "true").sum(),
      "| nothing sold yet:", (num.TOTALAMOUNTSOLD == 0).sum(), "of", len(s))

title("5. Trial run: 2019 Q1 tech startups, did they file again within 24 months?")
panel = df[df.QUARTER.isin(PANEL)]
first = (formd.tech_startups(panel[panel.QUARTER == "2019q1"])
         .sort_values(["FILED", "ACCESSIONNUMBER"]).drop_duplicates("CIK"))
print("Companies in the trial group:", len(first))
later = panel.merge(first[["CIK", "FILED", "FIRST_SALE", "ACCESSIONNUMBER"]],
                    on="CIK", suffixes=("", "_0"))
later = later[(later.ACCESSIONNUMBER != later.ACCESSIONNUMBER_0)
              & (later.FILED >= later.FILED_0)
              & (later.FILED <= later.FILED_0 + pd.DateOffset(months=24))]
new = later[(later.SUBMISSIONTYPE == "D")
            & (later.ISBUSINESSCOMBINATIONTRANS != "true")]
# A separate raise must have started selling after the first form was filed.
sep = new[new.FIRST_SALE > new.FILED_0]


def share(x):
    n = x.CIK.nunique()
    return f"{n:4d}  ({n / len(first):.1%})"


print("Any later filing, amendments included:      ", share(later))
print("Only amendments, no new notice:             ",
      share(later[~later.CIK.isin(new.CIK)]))
print("Any later NEW notice:                       ", share(new))
print("New notice whose first sale came afterwards:", share(sep))
gap = (sep.groupby("CIK").FILED.min() - first.set_index("CIK").FILED).dropna().dt.days
print("Days to that next notice:",
      gap.describe(percentiles=[.1, .25, .5, .75, .9]).round(0).to_dict())
amend = panel[panel.SUBMISSIONTYPE == "D/A"]
print("Amendments that link back to an earlier filing: "
      f"{(amend.PREVIOUSACCESSIONNUMBER != '').mean():.1%}")
