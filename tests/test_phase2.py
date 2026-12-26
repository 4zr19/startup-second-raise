"""Checks the Phase 2 rules on made-up rows. These rows are test cases only and
never enter the dataset.   Usage: python tests/test_phase2.py"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import phase2_data as p2  # noqa: E402

BASE = dict(ENTITYNAME="Test Co", ENTITYTYPE="Corporation", INDUSTRYGROUPTYPE="Other Technology",
            SUBMISSIONTYPE="D", ISAMENDMENT="false", ISBUSINESSCOMBINATIONTRANS="false",
            ISPOOLEDINVESTMENTFUNDTYPE="", FEDERALEXEMPTIONS_ITEMS_LIST="06b",
            YEAROFINC_TIMESPAN_CHOICE="withinFiveYears", TOTALAMOUNTSOLD="1000")
ALL = set(p2.FACTS) | set(BASE) | {"SIC_CODE"}


def run(*rows, extra_links=()):
    """rows: (company, filed, first sale, overrides). Returns {company: label}."""
    recs = []
    for n, (cik, filed, sale, over) in enumerate(rows):
        r = {c: "" for c in ALL} | BASE | over
        r |= dict(CIK=cik, ACCESSIONNUMBER=f"{n:04d}", FILED=pd.Timestamp(filed),
                  FIRST_SALE=pd.Timestamp(sale) if sale else pd.NaT)
        recs.append(r)
    f = pd.DataFrame(recs)
    links = pd.concat([f[["ACCESSIONNUMBER", "CIK"]],
                       pd.DataFrame(extra_links, columns=["ACCESSIONNUMBER", "CIK"])])
    first, _ = p2.first_time_filers(f, links, "2016-01-01", "2023-12-31")
    out = p2.label(first, f, links)
    return dict(zip(out.CIK, out.RAISED_AGAIN))


A = ("1", "2018-01-10", "2018-01-02", {})
AMEND = dict(SUBMISSIONTYPE="D/A", ISAMENDMENT="true")
CASES = [
    ("no later filing", run(A), {"1": 0}),
    ("separate later raise", run(A, ("1", "2019-01-10", "2019-01-02", {})), {"1": 1}),
    ("amendment is not a raise", run(A, ("1", "2019-01-10", "2019-01-02", AMEND)), {"1": 0}),
    ("same raise filed twice", run(A, ("1", "2018-03-10", "2018-01-02", {})), {"1": 0}),
    ("merger is not a raise",
     run(A, ("1", "2019-01-10", "2019-01-02", {"ISBUSINESSCOMBINATIONTRANS": "true"})), {"1": 0}),
    ("later notice with $0 sold",
     run(A, ("1", "2019-01-10", "2019-01-02", {"TOTALAMOUNTSOLD": "0"})), {"1": 0}),
    ("last allowed day", run(A, ("1", "2020-01-10", "2020-01-02", {})), {"1": 1}),
    ("one day too late", run(A, ("1", "2020-01-11", "2020-01-02", {})), {"1": 0}),
    ("filed before, so not first-time",
     run(("1", "2015-06-01", "2015-05-20", {}), A), {}),
    ("earlier amendment means not first-time",
     run(("1", "2015-06-01", "2015-05-20", AMEND), A), {}),
    ("earlier notice in another industry",
     run(("1", "2015-06-01", "2015-05-20", {"INDUSTRYGROUPTYPE": "Other"}), A), {}),
    ("earlier co-issuer means not first-time",
     run(("2", "2015-06-01", "2015-05-20", {}), A, extra_links=[("0000", "1")]), {}),
    ("$0 on first notice", run(("1", "2018-01-10", "", {"TOTALAMOUNTSOLD": "0"})), {}),
    ("SPV removed", run(("1", "2018-01-10", "2018-01-02", {"ENTITYNAME": "OG SPV 1 Inc"})), {}),
    ("SEC-registered company removed",
     run(("1", "2018-01-10", "2018-01-02", {"SIC_CODE": "7372"})), {}),
    ("corporation with Fund in name kept",
     run(("1", "2018-01-10", "2018-01-02", {"ENTITYNAME": "Test Fund Inc"})), {"1": 0}),
]
bad = 0
for name, got, want in CASES:
    ok = got == want
    bad += not ok
    print("PASS" if ok else "FAIL", name, "" if ok else f"got {got}, wanted {want}")
print(f"{len(CASES) - bad} of {len(CASES)} passed")
sys.exit(bool(bad))
