"""Checks the website's numbers against the reports and data, and that it works on its own.
Usage: python tests/test_site.py   (the website folder is not in the repository)"""
import json
import re
import sys
from html import unescape
from pathlib import Path

import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "website"
if not (SITE / "index.html").exists():
    print("SKIPPED: there is no website folder in this copy of the project")
    sys.exit()
page = (SITE / "index.html").read_text(encoding="utf-8")
raw = re.search(r'id="data">(.*?)</script>', page, re.S)[1]
D = json.loads(raw)
visible = " ".join(unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script).*?</\1>", " ", page, flags=re.S))).split())
passed = failed = 0


def report(name):
    return (ROOT / "reports" / name).read_text(encoding="utf-8")


def check(ok, what):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print("PASS" if ok else "FAIL", what)


d = pd.read_csv(ROOT / "data" / "first_time_filers.csv", dtype=str, keep_default_na=False)
test = d[d.FILED.str[:4].isin(["2022", "2023"])]
s = pd.read_csv(ROOT / "data" / "phase3_test_scores.csv")

# The headline and the four methods
ranges, n = report("phase8_ranges.txt"), D["n"]
line = "29.4% (24.6% to 34.7%)  about 90 of 306"
check(line in ranges and (n["hits"], n["picks"], n["tested"]) == (90, 306, 3061)
      and [round(n[k] * 100, 1) for k in ("rate", "low", "high", "everyone")] == [29.4, 24.6, 34.7, 21.8],
      "headline is 90 of 306, 29.4% (24.6% to 34.7%), against 21.8% overall")
top = s.nlargest(306, "basic_model")
check(top.RAISED_AGAIN.sum() == 90, "recounted from the scores: 90 of the top 306 raised again")
check([(m["name"], m["hits"], round(m["pair"], 3)) for m in D["methods"]] ==
      [("Guessing", 67, .5), ("Simple rule", 68, .531), ("Basic model", 90, .578), ("Stronger model", 90, .583)],
      "the stack stamps 67, 68, 90 and 90 filings")

# The game: right answers, no way to tell who the companies are
G = D["game"]
check(len(G["again"]) == 3061 and G["again"].count("1") == (test.RAISED_AGAIN.astype(int)).sum(),
      "the game holds all 3,061 test startups with the right number that raised again")
hidden = json.dumps(G).upper()
check(not [x for x in test.ENTITYNAME if x.upper() in hidden], "no company name in the game's data")
check(not [x for x in test.ACCESSIONNUMBER if x in page] and not [x for x in test.CIK if x.lstrip("0") in hidden],
      "no SEC number in the game's data")

# Details, years and funding
facts = report("phase4_facts.txt")
names = {"Accredited investors only": "accredited investors only", "Didn\u2019t advertise": "not advertised",
         "Declined to give revenue": "revenue: declined to say", "Corporation": "corporation",
         "Registered in Delaware": "Delaware company"}
check(len(D["details"]) == 5 and all(re.search(rf"^{re.escape(names[r['more']])}\s.*\s{r['moreRate']}\s*$", facts, re.M)
                                     for r in D["details"]), "all five details match the Phase 4 report")
late = pd.to_datetime(d.FILED)
full = d[late <= "2023-09-30"]
by_year = full.groupby(full.FILED.str[:4]).RAISED_AGAIN.agg(lambda v: v.astype(int).mean() * 100)
check(all(abs(by_year[r["year"]] - r["m24"][0]) < .06 for r in D["years"]["rows"]), "24-month rates recounted for all eight years")
table = report("phase8_windows.txt")
check(all(f"{r['m36'][0]:.1f}% ({r['m36'][1]:.1f}% to {r['m36'][2]:.1f}%)" in table for r in D["years"]["rows"]),
      "36-month rates and ranges match the Phase 8 report")
check(all(f"{r['year']},{r['funding']:.1f}," in report("us_vc_funding.csv") for r in D["years"]["rows"]),
      "venture funding matches the saved source table")

# Numbers typed into the text
small = report("phase8_small.txt")
check("top 10 per quarter: 37 of 80" in small and "top 10 per quarter: 5 of 30" in small and "top 10 of 369" in small
      and "37 of 80" in visible and "only 5 of 30" in visible and D["companies"]["total"] == 369,
      "37 of 80, 5 of 30 and 369 match the Phase 8 report")
check("Phase 3 model 0.546" in report("phase6_followup.txt") and "913 startups" in report("phase6_test.txt")
      and "54.6%" in visible and "913" in visible, "913 startups and 54.6% match the Phase 6 reports")
check("isn\u2019t success" in visible and "never file" in visible and "2024 startups" in visible,
      "the three most important limits are outside the folded part")

# Fact sheets
C = D["companies"]["list"]
listed = pd.read_csv(ROOT / "data" / "phase8_reading_list.csv", dtype=str).head(10)
check([c["name"] for c in C] == list(listed.ENTITYNAME) and all(c["name"] != c["name"].upper() for c in C),
      "the ten companies are the new list, none in all capitals")
check(all([x[0] for x in c["top"]] == ["Raised so far", "Investors so far", "Date filed"] for c in C),
      "raise, investors and date come first")
check(not re.search(r"\(?\d{3}\)?[ -]\d{3}-\d{4}\b", raw), "nothing that looks like a phone number")

# Works if the folder is published on its own
links = re.findall(r'(?:href|src)="([^"]+)"', page)
local = [x for x in links if not x.startswith(("https://", "#"))]
check(local == ["fact_sheets.pdf"] and all((SITE / x).is_file() for x in local), f"links inside the folder: {local}")
check((SITE / "fact_sheets.pdf").read_bytes() == (ROOT / "reports/fact_sheets/Top10_Fact_Sheets.pdf").read_bytes()
      and len(pymupdf.open(SITE / "fact_sheets.pdf")) == 10, "the PDF beside the page is the current one, ten pages")
check(not re.search(r'<(script|link|img|iframe)[^>]+(src|href)=', page) and "url(http" not in page,
      "the page loads nothing from the internet")
print(f"\n{passed} passed, {failed} failed")
sys.exit(bool(failed))
