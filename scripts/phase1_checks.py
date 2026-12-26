"""Phase 1 sanity checks on real rows.  Usage: python scripts/phase1_checks.py"""
import pandas as pd

import formd
from phase1_feasibility import df, first, new, panel, s, sep

pd.set_option("display.width", 200, "display.max_colwidth", 45)
print("\n\n######## CHECKS ########")

print("\n--- A. 20 random 'tech startups' (are these really startups?)")
print(s.sample(20, random_state=1)[["ENTITYNAME", "STATEORCOUNTRY", "ENTITYTYPE",
      "TOTALAMOUNTSOLD", "QUARTER"]].to_string(index=False))

print("\n--- B. Names that look like one-off investment vehicles")
veh = s.ENTITYNAME.str.contains(
    r"\b(?:FUND|SPV|CAPITAL|VENTURES?|INVESTORS?|PARTNERS|HOLDINGS?|SERIES|"
    r"CO-?INVEST\w*|ACQUISITION)\b", case=False, regex=True)
strict = s.ENTITYNAME.str.contains(r"\b(?:FUND|SPV|SERIES|CO-?INVEST\w*|INVESTORS?)\b",
                                   case=False, regex=True)
print(f"broad word list: {veh.sum()} ({veh.mean():.1%}); strict: {strict.sum()} ({strict.mean():.1%})")
print(s[strict].ENTITYNAME.sample(min(12, strict.sum()), random_state=1).to_list())

print("\n--- C. 12 random 'separate later raises' (first notice vs next notice)")
nxt = sep.sort_values("FILED").drop_duplicates("CIK")
d = first[["CIK", "ENTITYNAME", "FILED", "FIRST_SALE", "TOTALAMOUNTSOLD", "FILE_NUM"]].merge(
    nxt[["CIK", "FILED", "FIRST_SALE", "TOTALAMOUNTSOLD", "FILE_NUM"]], on="CIK",
    suffixes=("_1st", "_next"))
print(d.sample(12, random_state=2).drop(columns="CIK").to_string(index=False))
print("same SEC file number on both notices:", (d.FILE_NUM_1st == d.FILE_NUM_next).sum(),
      "| next notice within 90 days:",
      ((d.FILED_next - d.FILED_1st).dt.days < 90).sum(), "of", len(d))

print("\n--- D. Later new notices that did NOT count as separate")
rej = new[~new.CIK.isin(sep.CIK)]
print("companies:", rej.CIK.nunique(), "| same first-sale date as first notice:",
      rej[rej.FIRST_SALE == rej.FIRST_SALE_0].CIK.nunique(),
      "| no sale date yet:", rej[rej.FIRST_SALE.isna()].CIK.nunique())

print("\n--- E. Were the 2019 Q1 companies really first-time filers?")
# The SEC hands out company numbers (CIKs) in order, so a number lower than any
# issued around 1 Jan 2019 means the company was registered before the quarter.
early = panel[(panel.QUARTER == "2019q1") & (panel.FILED <= "2019-01-04")]
cut = early.CIK.astype(int).max()
old = first.CIK.astype(int) < cut
print(f"CIK cut-off {cut}: registered with the SEC before January 2019: "
      f"{old.sum()} of {len(first)} ({old.mean():.0%})")
rate = first.CIK.isin(sep.CIK).groupby(old.values).mean()
print("raise-again rate: newly registered {:.1%}, registered earlier {:.1%}".format(
    rate[False], rate[True]))

print("\n--- F. Same check inside our own window: 2021 Q1 tech startups")
f21 = formd.tech_startups(panel[panel.QUARTER == "2021q1"]).drop_duplicates("CIK")
prior = f21.CIK.isin(panel[panel.QUARTER != "2021q1"].CIK)
print(f"{prior.sum()} of {len(f21)} ({prior.mean():.0%}) had already filed during 2019-2020")

print("\n--- G. How late are first notices? (days from first sale to filing)")
lag = (s.FILED - s.FIRST_SALE).dt.days.dropna()
print(lag.describe(percentiles=[.25, .5, .75, .9]).round(0).to_dict(),
      f"| over 15 days: {(lag > 15).mean():.0%}")

print("\n--- H. First notices with nothing raised yet ($0 sold)")
zero = pd.to_numeric(first.TOTALAMOUNTSOLD) == 0
hit = first.CIK.isin(sep.CIK)
print(f"{zero.sum()} of {len(first)} had sold $0; {(hit & zero).sum()} of those are among the "
      f"{hit.sum()} 'raised again'")
print(f"rate if we require money raised the first time: {hit[~zero].sum()} of {(~zero).sum()} ({hit[~zero].mean():.1%})")
both = ~zero.values & ~old.values
print(f"and also newly registered: {hit[both].sum()} of {both.sum()} ({hit[both].mean():.1%})")
