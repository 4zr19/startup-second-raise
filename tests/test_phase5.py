"""Checks the finished fact sheets against values read separately from the filing
pages on sec.gov (December 26, 2026).   Usage: python tests/test_phase5.py"""
import sys
from pathlib import Path

import pymupdf
from docx import Document

FOLDER = Path(__file__).resolve().parent.parent / "reports" / "fact_sheets"
# name, state, formed, first sale, raised, target, investors, CIK
ON_SEC_GOV = [
    ("WithAI Research, Inc.", "New York", 2025, "March 17, 2026", 3978000, 3978000, 57, 2140890),
    ("OnPeak Weather Group, Inc.", "Colorado", 2026, "August 26, 2026", 3000000, 3000000, 2, 2152880),
    ("WALDEN ROBOTICS, INC.", "Massachusetts", 2025, "May 26, 2026", 302029487, 305574110, 42, 2144409),
    ("Ultra Robotics Corp.", "New York", 2024, "August 7, 2026", 57089457, 62089507, 53, 2151004),
    ("TechNovaTime, Inc.", "New Jersey", 2025, "August 14, 2025", 3260000, 3260000, 6, 2153441),
    ("General Cybernetics Corp", "Massachusetts", 2024, "August 26, 2026", 15306982, 15306982, 36, 2154072),
    ("Driven Ventures, Inc.", "Colorado", 2025, "July 8, 2026", 3257918, 5508038, 26, 2146799),
    ("Thira Inc.", "Washington", 2026, "June 30, 2026", 18549990, 20999997, 15, 2145129),
    ("Fab2, Inc.", "Texas", 2022, "August 21, 2026", 556021222, 587997030, 89, 2151752),
    ("Qualitate, Inc.", "New York", 2024, "August 3, 2026", 31852498, 31852498, 36, 2150632)]
SOLD = ["option|acquired", "debt|option", "equity", "equity|acquired", "debt|option",
        "equity|acquired|other", "equity", "equity", "equity|acquired", "equity|acquired"]
EARLIER = {"Ultra Robotics Corp.": "Brooklabs, Inc.", "Thira Inc.": "Thira LLC",
           "Fab2, Inc.": "Atomic Semi, Inc."}
WORDS = {"equity": "equity (shares)", "debt": "debt", "option": "option, warrant",
         "acquired": "securities to be acquired", "other": "other"}

doc = Document(FOLDER / "Top10_Fact_Sheets.docx")
pdf = pymupdf.open(FOLDER / "Top10_Fact_Sheets.pdf")
facts, boxes = doc.tables[0::2], doc.tables[1::2]
bad = 0


def check(ok, what):
    global bad
    bad += not ok
    if not ok:
        print("FAIL", what)


check(len(pdf) == len(facts) == len(boxes) == 10, "ten sheets on ten pages")
for i, (name, state, formed, sale, sold, target, n, cik) in enumerate(ON_SEC_GOV):
    rows = {r.cells[0].text: r.cells[1].text for r in facts[i].rows}
    page = pdf[i].get_text()
    check(page.startswith(name) and "My opinion" in page, f"{name}: whole sheet on page {i + 1}")
    check(f"Rank {i + 1} of 515" in page, f"{name}: rank")
    check(rows["Company"] == f"Delaware corporation, formed in {formed}", f"{name}: company")
    check(rows["Based in"] == state, f"{name}: state")
    check(rows["First sale"] == sale, f"{name}: first sale")
    check(rows["Raised so far"] == f"${sold:,}", f"{name}: raised")
    check(rows["Target"].startswith(f"${target:,} "), f"{name}: target")
    check(rows["Investors so far"] == str(n), f"{name}: investors")
    check(rows["Minimum investment"] == ("$1" if name.startswith("Driven") else "None ($0)"),
          f"{name}: minimum")
    check(rows.get("Earlier name") == EARLIER.get(name), f"{name}: earlier name")
    kinds = {k for k, w in WORDS.items() if w in rows["What it sold"].lower().split("; ")
             or any(part.startswith(w) for part in rows["What it sold"].lower().split("; "))}
    check(kinds == set(SOLD[i].split("|")), f"{name}: what it sold {kinds}")
    check(all(r.cells[2].text for r in facts[i].rows), f"{name}: every fact has a source")
    check(boxes[i].cell(0, 0).text == "", f"{name}: opinion left blank")
    check(any(f"/data/{cik}/" in (x.get("uri") or "") for x in pdf[i].get_links()),
          f"{name}: link to its own filing")
print("All checks passed" if not bad else f"{bad} checks failed")
sys.exit(bool(bad))
