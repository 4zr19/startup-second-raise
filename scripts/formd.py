"""Shared helpers: load Form D quarters and apply the project's filters."""
import io
import zipfile
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

# Company facts only. Street, phone, and the tables of people's names
# (RELATEDPERSONS, SIGNATURES, RECIPIENTS) are deliberately not loaded here.
# phase6_data.py reads only role boxes from RELATEDPERSONS, never names.
KEEP = {
    "FORMDSUBMISSION": ["ACCESSIONNUMBER", "FILE_NUM", "FILING_DATE", "SIC_CODE",
                        "SUBMISSIONTYPE", "TESTORLIVE"],
    "ISSUERS": ["ACCESSIONNUMBER", "IS_PRIMARYISSUER_FLAG", "CIK", "ENTITYNAME",
                "STATEORCOUNTRY", "JURISDICTIONOFINC", "ENTITYTYPE",
                "YEAROFINC_TIMESPAN_CHOICE", "YEAROFINC_VALUE_ENTERED"],
    "OFFERING": ["ACCESSIONNUMBER", "INDUSTRYGROUPTYPE", "REVENUERANGE",
                 "FEDERALEXEMPTIONS_ITEMS_LIST", "ISAMENDMENT",
                 "PREVIOUSACCESSIONNUMBER", "SALE_DATE", "YETTOOCCUR",
                 "MORETHANONEYEAR", "ISEQUITYTYPE", "ISDEBTTYPE",
                 "ISOPTIONTOACQUIRETYPE", "ISPOOLEDINVESTMENTFUNDTYPE",
                 "ISBUSINESSCOMBINATIONTRANS", "MINIMUMINVESTMENTACCEPTED",
                 "TOTALOFFERINGAMOUNT", "TOTALAMOUNTSOLD",
                 "HASNONACCREDITEDINVESTORS", "TOTALNUMBERALREADYINVESTED",
                 "SALESCOMM_DOLLARAMOUNT", "FINDERSFEE_DOLLARAMOUNT"],
}

FUND_INDUSTRIES = {"Pooled Investment Fund", "Investing", "Investment Banking"}
REAL_ESTATE_INDUSTRIES = {"Other Real Estate", "REITS and Finance", "Residential",
                          "Commercial", "Construction"}
TECH_INDUSTRIES = {"Other Technology", "Computers", "Telecommunications"}


def _table(z: zipfile.ZipFile, name: str) -> pd.DataFrame:
    member = next(n for n in z.namelist()
                  if n.split("/")[-1].lower() == f"{name}.tsv".lower())
    return pd.read_csv(io.BytesIO(z.read(member)), sep="\t", dtype=str, quoting=3,
                       keep_default_na=False, usecols=KEEP[name])


def zip_path(q: str):
    """The quarter's zip, or None. Some old files are named ..._d_0.zip."""
    return next(iter(sorted(RAW.glob(f"{q}_d*.zip"))), None)


def quarters(start: str, end: str) -> list:
    """All quarters from start to end, e.g. quarters("2019q1", "2021q1")."""
    out = [f"{y}q{n}" for y in range(int(start[:4]), int(end[:4]) + 1) for n in range(1, 5)]
    return [q for q in out if start <= q <= end]


def issuer_links(q: str) -> pd.DataFrame:
    """Every company named on each filing, including co-issuers."""
    with zipfile.ZipFile(zip_path(q)) as z:
        iss = _table(z, "ISSUERS")[["ACCESSIONNUMBER", "CIK"]]
    return iss.assign(CIK=iss.CIK.str.zfill(10)).drop_duplicates()


def load_quarter(q: str) -> pd.DataFrame:
    """One row per filing, using the primary company named on it."""
    with zipfile.ZipFile(zip_path(q)) as z:
        sub, iss, off = (_table(z, t) for t in KEEP)
    iss = iss[iss.IS_PRIMARYISSUER_FLAG == "YES"]
    df = (sub.merge(iss, on="ACCESSIONNUMBER", validate="1:1")
             .merge(off, on="ACCESSIONNUMBER", validate="1:1"))
    assert len(df) == len(sub), f"{q}: lost rows while joining tables"
    df["QUARTER"] = q
    df["FILED"] = pd.to_datetime(df.FILING_DATE, format="mixed").dt.normalize()
    df["FIRST_SALE"] = pd.to_datetime(df.SALE_DATE, format="mixed", errors="coerce")
    df["CIK"] = df.CIK.str.zfill(10)
    return df


def load(quarters) -> pd.DataFrame:
    return pd.concat([load_quarter(q) for q in quarters], ignore_index=True)


def filter_steps(df: pd.DataFrame):
    """The filters in order, as (plain-English label, rows that pass)."""
    fund = (df.INDUSTRYGROUPTYPE.isin(FUND_INDUSTRIES)
            | (df.ISPOOLEDINVESTMENTFUNDTYPE == "true")
            | df.FEDERALEXEMPTIONS_ITEMS_LIST.str.contains("3C", regex=False))
    return [
        ("New notices only (drop amendments)",
         (df.SUBMISSIONTYPE == "D") & (df.ISAMENDMENT == "false")),
        ("Drop investment funds", ~fund),
        ("Drop real estate and construction",
         ~df.INDUSTRYGROUPTYPE.isin(REAL_ESTATE_INDUSTRIES)),
        ("Keep technology industries", df.INDUSTRYGROUPTYPE.isin(TECH_INDUSTRIES)),
        ("Drop mergers and acquisitions", df.ISBUSINESSCOMBINATIONTRANS != "true"),
        ("Keep companies 5 years old or less",
         df.YEAROFINC_TIMESPAN_CHOICE.isin(["withinFiveYears", "yetToBeFormed"])),
        ("Keep corporations and LLCs (drop partnerships, trusts)",
         df.ENTITYTYPE.isin(["Corporation", "Limited Liability Company"])),
    ]


def tech_startups(df: pd.DataFrame) -> pd.DataFrame:
    keep = pd.Series(True, index=df.index)
    for _, mask in filter_steps(df):
        keep &= mask
    return df[keep]
