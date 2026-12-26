"""Recount every Phase 2 label a second way: plain Python reading the raw SEC
files, sharing no code with phase2_data.py.  Usage: python scripts/phase2_recount.py"""
import csv
import io
import zipfile
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def rows(z, table):
    name = next(n for n in z.namelist() if n.upper().endswith(table + ".TSV"))
    text = io.TextIOWrapper(z.open(name), encoding="utf-8", newline="\n")
    yield from csv.DictReader(text, delimiter="\t", quoting=csv.QUOTE_NONE)


def day(text):
    text = text.strip()
    if not text:
        return None
    for value, fmt in ((text[:10], "%Y-%m-%d"), (text, "%d-%b-%Y"), (text, "%d-%b-%y")):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"unknown date {text!r}")


def two_years_on(d):
    return date(d.year + 2, d.month, 28 if (d.month, d.day) == (2, 29) else d.day)


companies = {}
with open(ROOT / "data" / "first_time_filers.csv", encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f):
        companies[int(r["CIK"])] = r

history = defaultdict(list)
for year in range(2011, 2026):
    for n in range(1, 5):
        path = next((ROOT / "data" / "raw").glob(f"{year}q{n}_d*.zip"))
        with zipfile.ZipFile(path) as z:
            wanted = defaultdict(set)
            for r in rows(z, "ISSUERS"):
                if int(r["CIK"]) in companies:
                    wanted[r["ACCESSIONNUMBER"]].add(int(r["CIK"]))
            filed = {r["ACCESSIONNUMBER"]: (day(r["FILING_DATE"]), r["SUBMISSIONTYPE"])
                     for r in rows(z, "FORMDSUBMISSION") if r["ACCESSIONNUMBER"] in wanted}
            for r in rows(z, "OFFERING"):
                a = r["ACCESSIONNUMBER"]
                for cik in wanted.get(a, ()):
                    history[cik].append((*filed[a], a, day(r["SALE_DATE"]),
                                         float(r["TOTALAMOUNTSOLD"] or 0),
                                         r["ISBUSINESSCOMBINATIONTRANS"] == "true"))

earlier = wrong = yes = 0
for cik, c in companies.items():
    start = date.fromisoformat(c["FILED"][:10])
    earlier += any(h[0] < start for h in history[cik])
    again = any(kind == "D" and a != c["ACCESSIONNUMBER"] and not merger and sold > 0
                and sale and sale > start and start <= when <= two_years_on(start)
                for when, kind, a, sale, sold, merger in history[cik])
    yes += again
    wrong += again != (c["RAISED_AGAIN"] == "1")
print("=== Independent recount from the raw files ===")
print(f"companies {len(companies):,} | raised again {yes:,} | labels that disagree {wrong} | "
      f"companies with any earlier filing {earlier}")
