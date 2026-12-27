"""Checks the finished fact sheets against values read separately from the filing
pages on sec.gov (December 26, 2026).   Usage: python tests/test_phase5.py"""
import sys
from pathlib import Path

import pymupdf
from docx import Document

FOLDER = Path(__file__).resolve().parent.parent / "reports" / "fact_sheets"
# name, state, registered, formed, first sale, raised, target, investors, CIK
ON_SEC_GOV = [
    ("Sibel Technologies Inc.", "Delaware", "Delaware", 2025, "January 16, 2026", 1000000, 1000000, 17, 2134851),
    ("Universal Graphene Products, Inc.", "Oregon", "Delaware", 2026, "July 31, 2026", 800000, 1250000, 12, 2150321),
    ("Vigilis, Inc.", "Washington", "Delaware", 2025, "July 29, 2026", 1200000, 2000000, 9, 2151636),
    ("Parle Systems, Inc.", "Virginia", "Delaware", 2026, "August 28, 2026", 550000, 550000, 7, 2152362),
    ("Blackout Technologies, Inc.", "New York", "Delaware", 2026, "August 14, 2026", 300000, 300000, 1, 2152031),
    ("Analytical Insider Inc", "Colorado", "Delaware", 2026, "July 27, 2026", 165000, 300000, 6, 2153267),
    ("RevenueLens.ai Inc.", "Delaware", "Delaware", 2025, "June 18, 2025", 640000, 640000, 11, 2146647),
    ("Quick Custom Intelligence, Inc.", "California", "Delaware", 2026, "July 1, 2026", 1733438, 1733438, 13, 2144112),
    ("EAI Holdings, Inc.", "Colorado", "Colorado", 2025, "June 18, 2026", 400000, 400000, 3, 2145973),
    ("Grex Defense, Inc.", "Colorado", "Delaware", 2026, "September 18, 2026", 525000, 3000000, 8, 2155302)]
SOLD = ["equity|option|acquired", "option|acquired", "option|acquired", "safe", "debt|option|acquired",
        "safe", "safe", "equity|option", "option", "safe"]
EARLIER = {"Quick Custom Intelligence, Inc.": "Quick Custom Intelligence, LLC"}
WORDS = {"equity": "equity (shares)", "debt": "debt", "option": "option, warrant",
         "acquired": "securities to be acquired", "safe": "simple agreement for future equity",
         "other": "other"}

doc = Document(FOLDER / "Top10_Fact_Sheets.docx")
pdf = pymupdf.open(FOLDER / "Top10_Fact_Sheets.pdf")
tops, facts = doc.tables[0::2], doc.tables[1::2]
bad = 0


def check(ok, what):
    global bad
    bad += not ok
    if not ok:
        print("FAIL", what)


check(len(pdf) == len(facts) == len(tops) == 10, "ten sheets on ten pages")
for i, (name, state, home, formed, sale, sold, target, n, cik) in enumerate(ON_SEC_GOV):
    rows = {r.cells[1].text: r.cells[2].text for r in facts[i].rows}
    top = [c.paragraphs[1].text for c in tops[i].rows[0].cells]
    page = pdf[i].get_text()
    check(page.startswith(name) and "not the same as success" in " ".join(page.split()), f"{name}: whole sheet on page {i + 1}")
    check(f"Rank {i + 1} of 369" in page, f"{name}: rank")
    check(rows["Company"] == f"{home} corporation, formed in {formed}", f"{name}: company")
    check(rows["Based in"] == state, f"{name}: state")
    check(rows["First sale"].startswith(f"{sale} ("), f"{name}: first sale")
    check(top[0] == f"${sold:,}", f"{name}: raised")
    check(rows["Target"].startswith(f"${target:,} "), f"{name}: target")
    check(top[1] == str(n), f"{name}: investors")
    check(top[2].endswith(", 2026"), f"{name}: date filed")
    check(rows["Smallest investment"] == ("$1" if name.startswith("EAI") else "None ($0)"),
          f"{name}: minimum")
    check(rows.get("Earlier name") == EARLIER.get(name), f"{name}: earlier name")
    kinds = {k for k, w in WORDS.items() if any(
        part.startswith((w, "safe (" + w)) for part in rows["What it sold"].lower().split("; "))}
    check(kinds == set(SOLD[i].split("|")), f"{name}: what it sold {kinds}")
    check(all(r.cells[0].text for r in facts[i].rows), f"{name}: every fact has an item number")
    check("opinion" not in page.lower(), f"{name}: no opinion box")
    later = "Filed for another $13.4 million on August 11, 2026." in " ".join(page.split())
    check(later == name.startswith("Quick Custom"), f"{name}: second filing shown only where it belongs")
    check(any(f"/data/{cik}/" in (x.get("uri") or "") for x in pdf[i].get_links()),
          f"{name}: link to its own filing")
print("All checks passed" if not bad else f"{bad} checks failed")
sys.exit(bool(bad))
