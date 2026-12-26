"""Turn a first Form D filing into model inputs. Only facts on that form are used:
nothing about later filings, and no company or people names."""
import numpy as np
import pandas as pd

# The only columns the models are allowed to see.
ALLOWED = ["FILED", "FIRST_SALE", "STATEORCOUNTRY", "JURISDICTIONOFINC", "ENTITYTYPE",
           "YEAROFINC_VALUE_ENTERED", "INDUSTRYGROUPTYPE", "REVENUERANGE",
           "FEDERALEXEMPTIONS_ITEMS_LIST", "MORETHANONEYEAR", "ISEQUITYTYPE", "ISDEBTTYPE",
           "ISOPTIONTOACQUIRETYPE", "MINIMUMINVESTMENTACCEPTED", "TOTALOFFERINGAMOUNT",
           "TOTALAMOUNTSOLD", "HASNONACCREDITEDINVESTORS", "TOTALNUMBERALREADYINVESTED",
           "SALESCOMM_DOLLARAMOUNT", "FINDERSFEE_DOLLARAMOUNT"]
# States with 200 or more filers in 2016-2019; the rest are grouped.
BIG_STATES = ["CA", "NY", "MA", "TX", "WA", "CO", "FL"]
CATEGORIES = ["state", "industry", "revenue"]


def build(df: pd.DataFrame) -> pd.DataFrame:
    d = df[ALLOWED]

    def num(c):
        return pd.to_numeric(d[c], errors="coerce")

    sold, target = num("TOTALAMOUNTSOLD"), num("TOTALOFFERINGAMOUNT")
    investors = num("TOTALNUMBERALREADYINVESTED")
    filed, sale = pd.to_datetime(d.FILED), pd.to_datetime(d.FIRST_SALE, errors="coerce")
    rules = d.FEDERALEXEMPTIONS_ITEMS_LIST.str.split(", ")
    state = d.STATEORCOUNTRY.where(
        d.STATEORCOUNTRY.isin(BIG_STATES),
        np.where(d.STATEORCOUNTRY.str.contains(r"\d"), "outside US", "other US"))
    revenue = d.REVENUERANGE.map(lambda v: {
        "Decline to Disclose": "declined", "No Revenues": "none",
        "Not Applicable": "not given", "": "not given"}.get(v, "has revenue"))

    def yes(cond):
        return pd.Series(cond, index=d.index).astype(float)

    # log10 shrinks huge amounts, so one $2.6 billion form can't dominate.
    return pd.DataFrame({
        "amount_raised": np.log10(sold.clip(lower=1)),
        "amount_sought": np.log10(target.clip(lower=1)),
        "no_fixed_target": yes(target.isna()),
        "share_of_target_raised": (sold / target).clip(0, 1),
        "investors": np.log10(investors.clip(lower=0) + 1),
        "average_per_investor": np.log10((sold / investors.clip(lower=1)).clip(lower=1)),
        "minimum_investment": np.log10(num("MINIMUMINVESTMENTACCEPTED").clip(lower=0) + 1),
        "company_age": (filed.dt.year - num("YEAROFINC_VALUE_ENTERED")).clip(0, 6),
        "days_sale_to_filing": np.log10((filed - sale).dt.days.clip(lower=0) + 1),
        "is_llc": yes(d.ENTITYTYPE == "Limited Liability Company"),
        "delaware": yes(d.JURISDICTIONOFINC.str.upper() == "DELAWARE"),
        "advertised_publicly_506c": yes(rules.map(lambda x: "06c" in x)),
        "private_506b": yes(rules.map(lambda x: "06b" in x)),
        "lasts_over_a_year": yes(d.MORETHANONEYEAR == "true"),
        "sells_equity": yes(d.ISEQUITYTYPE == "true"),
        "sells_debt": yes(d.ISDEBTTYPE == "true"),
        "sells_options": yes(d.ISOPTIONTOACQUIRETYPE == "true"),
        "non_accredited_investors": yes(d.HASNONACCREDITEDINVESTORS == "true"),
        "paid_sales_fees": yes((num("SALESCOMM_DOLLARAMOUNT").fillna(0)
                                + num("FINDERSFEE_DOLLARAMOUNT").fillna(0)) > 0),
        "state": state.astype(str), "industry": d.INDUSTRYGROUPTYPE.astype(str),
        "revenue": revenue.astype(str)})
