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

links = re.findall(r'(?:href|src)="([^"]+)"', page)

# My take, the name and the last details
TAKE = """I don't believe in investing based on this list. The model ranks the data without understanding the idea of
the company or the people behind it. For most of them, I couldn't really tell either whether it would be a good company
or not. One example is Quick Custom Intelligence. Using only its first filing, the model ranked it 8th of 369.
28 days after that filing, the company filed for another
$13.4 million, more than the first raises of the other nine combined. So by this project's rule, the model got this one
right, but partly for the wrong reason. The form says the company was formed in 2026, but that's the new corporation. It
used to be an LLC, and the business really started in 2020. Although the data did give some results, it's not enough. The idea and the people behind it matter more, and you
only learn that by hearing the pitch."""
plain = re.sub(r"\s+([,.])", r"\1", visible.replace("\u2019", "'"))
check(" ".join(TAKE.split()) in plain, "My take matches the approved text word for word")
check(page.index('id="names"') < page.index('id="takeTitle"') < page.index("<footer"), "My take comes right after the ten companies")
raised = listed.TOTALAMOUNTSOLD.astype(float)
qci = listed.CIK.astype(int) == 2144112
check(int(listed.RANK[qci].iloc[0]) == 8 and raised[~qci].sum() == 5_580_000 < 13_382_776,
      "ranked 8th, and the other nine add up to $5,580,000, less than $13,382,776")
check(re.search(r'000214411226000002/[^"]*">\$13\.4 million<', page) and re.search(r'globenewswire[^"]*/2026/04/16/3275475/[^"]*">started in 2020<', page),
      "$13.4 million and 2020 link to their sources")
later = [c for c in C if c["later"]]
check([c["name"] for c in later] == ["Quick Custom Intelligence, Inc."] and later[0]["later"][0] ==
      "Filed for another $13.4 million on August 11, 2026. It's a separate filing, but it could be part of the same deal.",
      "the second filing appears on that company's sheet only")
pdf_text = " ".join(" ".join(x.get_text() for x in pymupdf.open(SITE / "fact_sheets.pdf")).split())
gone = ("My opinion", "Saved only in this browser", "What I took from this", "localStorage", "<textarea")
check(not [g for g in gone if g.lower() in (page + pdf_text).lower()], "no opinion boxes or browser note in the site or PDF")
quick = report("phase9_quick_second_filings.txt")
check("252 (7.1%)" in quick and "28.8% (24.0% to 34.1%), 88 of 306" in quick and "20.6% (19.3% to 22.1%)" in quick
      and "28.8% of the model's top picks raised again, against 20.6% overall (added later)" in plain
      and "first Form D isn't always its first raise" in plain, "both new limits are there and match the Phase 9 report")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
check("<title>Second Raise" in page and "<b>Second Raise</b>" in page and readme.startswith("# Second Raise")
      and "Only 3 in 10 of the model\u2019s top picks raised again." in page, "named Second Raise, headline unchanged")
check(all(x in links for x in ("https://github.com/4zr19/startup-second-raise", "https://4zr19.github.io/vc-deal-engine/",
                               "https://4zr19.github.io/vc-deal-nnue-engine/")), "three project links at the bottom")
check(all(x in readme for x in ("29.4% (24.6% to 34.7%)", "0.578 (0.555 to 0.602)", "Claude Code"))
      and not [x for x in re.findall(r"\]\(([^)#]+)\)", readme) if not x.startswith("http") and not (ROOT / x).exists()],
      "README numbers match and its links to files work")
check("in December 2026, using only each startup's first filing" in " ".join(readme.split())
      and "isn't a prediction made in advance" in " ".join(readme.split()), "README says when and how the list was ranked")

# Works if the folder is published on its own
flow = (ROOT / ".github" / "workflows" / "publish-site.yml").read_text(encoding="utf-8")
check(re.findall(r"website/(\S+)", flow.split("run: |")[1].split("- name")[0]) == ["index.html", "fact_sheets.pdf"],
      "the publishing setup copies the page and the PDF, nothing else")
local = [x for x in links if not x.startswith(("https://", "#"))]
check(local == ["fact_sheets.pdf"] and all((SITE / x).is_file() for x in local), f"links inside the folder: {local}")
check((SITE / "fact_sheets.pdf").read_bytes() == (ROOT / "reports/fact_sheets/Top10_Fact_Sheets.pdf").read_bytes()
      and len(pymupdf.open(SITE / "fact_sheets.pdf")) == 10, "the PDF beside the page is the current one, ten pages")
check(not re.search(r'<(script|link|img|iframe)[^>]+(src|href)=', page) and "url(http" not in page,
      "the page loads nothing from the internet")
print(f"\n{passed} passed, {failed} failed")
sys.exit(bool(failed))
