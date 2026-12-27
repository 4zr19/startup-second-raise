"""Builds website/index.html from the project's real results.
Usage: .venv\\Scripts\\python.exe website\\build.py

Nothing in the game's data names a company. Amounts are rounded, very large raises and rare
places are grouped, dates show only the month, and the order is shuffled. The website folder is
in .gitignore, so it stays on this computer.
"""
import base64
import csv
import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binom, binomtest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts"))
import phase3_model as p3  # noqa: E402
import phase5_sheets as sheets  # noqa: E402
from phase4_results import auc  # noqa: E402
from phase7_coverage import STATES  # noqa: E402

STATE_NAMES = {v: k.title().replace(" Of ", " of ") for k, v in STATES.items()} | {"PR": "Puerto Rico"}
REVENUE = {"Decline to Disclose": "Not disclosed", "No Revenues": "None",
           "Not Applicable": "Not applicable", "": "Left blank"}
ROUNDS = 10
DETAILS = {  # (less often, more often) in reports/phase4_facts.txt: item on the form, words on the page
    ("not Delaware", "Delaware company"): ("1", "Registered elsewhere", "Registered in Delaware"),
    ("LLC", "corporation"): ("1", "LLC", "Corporation"),
    ("0-3 investors", "4 or more investors"): ("14", "0 to 3 investors", "4 or more investors"),
    ("raised under $250k", "raised $250k or more"): ("13", "Raised under $250,000", "Raised $250,000 or more"),
    ("advertised publicly (506c)", "not advertised"): ("6", "Advertised the raise publicly", "Didn\u2019t advertise"),
    ("accepts non-accredited investors", "accredited investors only"):
        ("14", "Open to non-accredited investors", "Accredited investors only"),
    ("revenue: none", "revenue: declined to say"): ("5", "Said it had no revenue", "Declined to give revenue"),
    ("based in California", "based elsewhere"): ("2", "Based in California", "Based outside California")}


def report(name):
    return (ROOT / "reports" / name).read_text(encoding="utf-8")


def money(v):
    """Two significant figures, so an exact amount can't be looked up."""
    v = float(v)
    if v >= 1e8:
        return "Over $100 million"
    if v < 1000:
        return "Under $1,000"
    v = float(f"{v:.2g}")
    return f"${v / 1e6:g} million" if v >= 1e6 else f"${v:,.0f}"


def filings():
    d = pd.read_csv(ROOT / "data" / "first_time_filers.csv", dtype=str, keep_default_na=False)
    d = d[d.FILED.str[:4].isin(["2022", "2023"])]
    s = pd.read_csv(ROOT / "data" / "phase3_test_scores.csv", dtype={"ACCESSIONNUMBER": str})
    t = d.merge(s[["ACCESSIONNUMBER", "basic_model"]], on="ACCESSIONNUMBER", validate="1:1")
    assert len(t) == len(s) == len(d)
    t = t.sample(frac=1, random_state=0).reset_index(drop=True)

    def grouped(names, least, other):
        return names.where(names.map(names.value_counts()) >= least, other)

    where = grouped(t.JURISDICTIONOFINC.str.title().str.replace(" Of ", " of "), 10, "Other")
    kind = t.ENTITYTYPE.map({"Corporation": "corporation", "Limited Liability Company": "LLC"})
    kind = np.where(where == "Other", kind.str[0].str.upper() + kind.str[1:] + ", registered elsewhere",
                    where + " " + kind)
    formed = t.YEAROFINC_VALUE_ENTERED.map(lambda y: f", formed {y}" if y else ", year not given")
    based = t.STATEORCOUNTRY.map(lambda c: STATE_NAMES.get(c, "Outside the US"))
    sold = [", ".join(n for f, n in ((e, "shares"), (b, "debt"), (o, "options")) if f == "true")
            .capitalize() or "Another type" for e, b, o in
            zip(t.ISEQUITYTYPE, t.ISDEBTTYPE, t.ISOPTIONTOACQUIRETYPE)]
    n = t.TOTALNUMBERALREADYINVESTED.astype(int)
    cols = {
        "filed": pd.to_datetime(t.FILED).dt.strftime("%b %Y"),
        "company": pd.Series(kind) + formed,
        "based": grouped(based, 10, "Another state"),
        "revenue": t.REVENUERANGE.map(lambda v: REVENUE.get(v, "Has revenue")),
        "sold": pd.Series(sold),
        "minimum": t.MINIMUMINVESTMENTACCEPTED.map(lambda v: money(v) if float(v) > 0 else "None"),
        "raised": t.TOTALAMOUNTSOLD.map(money),
        "target": t.TOTALOFFERINGAMOUNT.map(lambda v: "No fixed target" if v == "Indefinite" else money(v)),
        "investors": n.map(lambda k: "Over 500" if k > 500 else f"{k:,}")}
    out = {}
    for name, c in cols.items():
        codes, values = pd.factorize(c)
        out[name] = {"values": list(values), "codes": codes.tolist()}
    y = t.RAISED_AGAIN.astype(int)
    return {"facts": out, "again": "".join(map(str, y)),
            "order": t.basic_model.rank(method="dense").astype(int).tolist()}


def numbers():
    s = pd.read_csv(ROOT / "data" / "phase3_test_scores.csv")
    y, p = s.RAISED_AGAIN.to_numpy(), s.basic_model.to_numpy()
    picks = round(len(y) * .10)
    hits = round(p3.top_hit_rate(y, p) * len(y) * .10)
    ci = binomtest(hits, picks).proportion_ci(method="wilson")
    right = auc(y, p)
    k = np.arange(ROUNDS + 1)
    coin, model = binom.pmf(k, ROUNDS, .5), binom.pmf(k, ROUNDS, right)
    return {"tested": len(y), "picks": picks, "hits": hits, "rate": hits / picks, "low": ci.low,
            "high": ci.high, "everyone": y.mean(), "pairRight": right, "rounds": ROUNDS,
            "coinWins": sum(coin[i] * model[:i].sum() for i in k), "coinTies": (coin * model).sum()}


def methods():
    """What each method's 306 top picks did, with the 95% ranges from Phase 8."""
    s = pd.read_csv(ROOT / "data" / "phase3_test_scores.csv")
    y, picks, text = s.RAISED_AGAIN.to_numpy(), round(len(s) * .10), report("phase8_ranges.txt")
    out = [{"name": "Guessing", "hits": round(y.mean() * picks), "rate": y.mean(), "pair": .5}]
    for name, col in (("Simple rule", "simple_rule"), ("Basic model", "basic_model"),
                      ("Stronger model", "stronger_model")):
        rate = p3.top_hit_rate(y, s[col].to_numpy())
        m = re.search(rf"^{name}, its top 10%\s+([\d.]+)% \(([\d.]+)% to ([\d.]+)%\)", text, re.M)
        assert f"{rate:.1%}" == m[1] + "%"
        out.append({"name": name, "hits": round(rate * picks), "rate": rate, "low": float(m[2]) / 100,
                    "high": float(m[3]) / 100, "pair": auc(y, s[col].to_numpy())})
    return out


def details():
    """The five widest gaps among 2022-2023 startups."""
    rates = {m[0].strip(): (float(m[1]), float(m[2])) for m in re.findall(
        r"^(\S.*?)\s{2,}[\d.]+\s+([\d.]+)\s+[\d.]+\s+([\d.]+)\s*$", report("phase4_facts.txt"), re.M)}
    rows = [{"item": item, "less": less, "more": more, "lessRate": rates[a][1], "moreRate": rates[b][1],
             "then": rates[b][0] - rates[a][0]} for (a, b), (item, less, more) in DETAILS.items()]
    rows = sorted(rows, key=lambda r: r["lessRate"] - r["moreRate"])[:5]
    # Each one pointed the same way for 2016-2019 startups, with a wider gap.
    assert all(r["then"] > r["moreRate"] - r["lessRate"] > 0 for r in rows)
    return rows


def years():
    """Shares within 24 and 36 months for the same startups, plus US venture funding as context."""
    three = r"([\d.]+)% \(([\d.]+)% to ([\d.]+)%\)"
    text = report("phase8_windows.txt")
    found = re.findall(rf"^(\d{{4}}(?:-\d{{4}})?)\s+([\d,]+)\s+{three}\s+{three}", text, re.M)
    lines = [r for r in report("us_vc_funding.csv").splitlines() if not r.startswith("#")]
    money = {r["year"]: float(r["us_deal_value_billion_usd"]) for r in csv.DictReader(lines)}
    rows = {r[0]: {"startups": int(r[1].replace(",", "")), "m24": [float(v) for v in r[2:5]],
                   "m36": [float(v) for v in r[5:8]]} for r in found}
    gap = [float(re.search(rf"within {m} months: ([\d.]+) points", text)[1]) for m in (24, 36)]
    single = [{"year": y, "funding": money[y], **v} for y, v in rows.items() if "-" not in y]
    assert len(single) == 8 and sum(r["startups"] for r in single) == 11673
    return {"rows": single, "early": rows["2016-2019"]["m36"][0], "late": rows["2022-2023"]["m36"][0], "gap": gap}


def companies():
    top, total = sheets.load_top()
    out = []
    for r in top.itertuples():
        up, down = sheets.reasons(r)
        out.append({"id": r.ACCESSIONNUMBER, "name": r.ENTITYNAME, "link": sheets.form_link(r),
                    "top": sheets.headline(r), "facts": sheets.fact_rows(r), "up": up, "down": down, "later": sheets.LATER.get(r.CIK)})
    return {"total": total, "list": out}


def main():
    data = {"n": numbers(), "game": filings(), "methods": methods(), "details": details(),
            "years": years(), "companies": companies()}
    page = (HERE / "template.html").read_text(encoding="utf-8")
    for tag, name in (("LF400", "libre-franklin-latin-400"), ("LF600", "libre-franklin-latin-600"),
                      ("LF800", "libre-franklin-latin-800"), ("CP400", "courier-prime-latin-400")):
        font = (HERE / "fonts" / f"{name}-normal.woff2").read_bytes()
        assert page.count(f"__{tag}__") == 1
        page = page.replace(f"__{tag}__", base64.b64encode(font).decode())
    assert page.count("__DATA__") == 1
    # "<" is escaped so no text from a form can ever be read as page code.
    page = page.replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c"))
    (HERE / "index.html").write_text(page, encoding="utf-8")
    print(f"Built website/index.html, {len(page) / 1024:.0f} KB")
    print({k: round(float(v), 4) for k, v in data["n"].items()})
    # A copy sits beside the page, so the link still works if this folder is published on its own.
    shutil.copyfile(ROOT / "reports" / "fact_sheets" / "Top10_Fact_Sheets.pdf", HERE / "fact_sheets.pdf")


if __name__ == "__main__":
    main()
