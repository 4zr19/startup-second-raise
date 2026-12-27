"""Checks the Phase 8 results a second way.  Usage: python tests/test_phase8.py

The 36-month answers are recounted with plain Python from the raw SEC files, sharing
no counting code with phase8_more_checks.py."""
import csv
import io
import math
import sys
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def rows(z, table):
    name = next(n for n in z.namelist() if n.upper().endswith(table + ".TSV"))
    text = io.TextIOWrapper(z.open(name), encoding="utf-8", newline="\n")
    yield from csv.DictReader(text, delimiter="\t", quoting=csv.QUOTE_NONE)


def day(text):
    text = text.strip()
    for value, fmt in ((text[:10], "%Y-%m-%d"), (text, "%d-%b-%Y"), (text, "%d-%b-%y")):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def later(d, years):
    return date(d.year + years, d.month, 28 if (d.month, d.day) == (2, 29) else d.day)


def read(path):
    """Every new, non-merger notice with money raised: (CIK, filed, first sale)."""
    out = []
    with zipfile.ZipFile(path) as z:
        filed = {r["ACCESSIONNUMBER"]: day(r["FILING_DATE"]) for r in rows(z, "FORMDSUBMISSION")
                 if r["SUBMISSIONTYPE"] == "D"}
        good = {r["ACCESSIONNUMBER"]: day(r["SALE_DATE"]) for r in rows(z, "OFFERING")
                if r["ACCESSIONNUMBER"] in filed and float(r["TOTALAMOUNTSOLD"] or 0) > 0
                and r["ISBUSINESSCOMBINATIONTRANS"] != "true"}
        for r in rows(z, "ISSUERS"):
            a = r["ACCESSIONNUMBER"]
            if good.get(a):
                out.append((int(r["CIK"]), filed[a], good[a]))
    return out


def main():
    import numpy as np
    import pandas as pd

    import phase2_data as p2
    import phase3_model as p3
    import phase8_more_checks as p8
    from phase4_results import models

    w = pd.read_csv(p8.WINDOWS, parse_dates=["FILED"])
    paths = [next((ROOT / "data" / "raw").glob(f"{y}q{n}_d*.zip"))
             for y in range(2016, 2027) for n in range(1, 5) if (y, n) <= (2026, 3)]
    history = defaultdict(list)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for part in pool.map(read, paths):
            for cik, filed, sale in part:
                history[cik].append((filed, sale))
    wrong = {24: 0, 36: 0}
    for cik, start, r24, r36 in zip(w.CIK, w.FILED.dt.date, w.R24, w.R36):
        for months, r in ((24, r24), (36, r36)):
            again = any(sale > start and start <= filed <= later(start, months // 12)
                        for filed, sale in history[cik])
            wrong[months] += again != bool(r)
    print(f"Recounted {len(w):,} startups from {len(paths)} raw files. Answers that disagree: "
          f"{wrong[24]} at 24 months, {wrong[36]} at 36 months")

    # The 95% range, worked out by hand for 22 of 80.
    k, n, z = 22, 80, 1.959964
    mid, half = (k + z * z / 2) / (n + z * z), z * math.sqrt(k * (n - k) / n + z * z / 4) / (n + z * z)

    d, X, _ = p3.load(2022, 2023)
    saved = pd.read_csv(ROOT / "data" / "phase3_test_scores.csv")
    now = models()["Basic model"].score(X)
    s = pd.read_csv(ROOT / "data" / "phase5_scores.csv", dtype=str, keep_default_na=False)
    lst = pd.read_csv(p8.LIST, dtype=str, keep_default_na=False)
    small = s[p2.money(s.TOTALAMOUNTSOLD) < p8.SMALL]
    trained = pd.read_csv(ROOT / "data" / "phase6_filers.csv", dtype=str).CIK
    f = pd.read_csv(p8.FUNDING, comment="#")
    checks = {
        "36-month recount agrees for every startup": wrong == {24: 0, 36: 0},
        "every startup has a full 36 months of data":
            (w.FILED + pd.DateOffset(months=36)).max() <= pd.Timestamp("2026-09-30"),
        "nobody who raised by month 24 is missing at month 36": (w.R36 >= w.R24).all(),
        "95% range matches the hand calculation":
            p8.share(k, n) == f"{k / n:.1%} ({mid - half:.1%} to {mid + half:.1%})",
        "model gives exactly its Phase 3 scores (not retuned)":
            np.allclose(now, saved.basic_model, atol=1e-12) and (d.CIK.astype(int) == saved.CIK).all(),
        "reading list holds every recent filer under $2M, best score first":
            lst.CIK.tolist() == small.CIK.tolist()
            and lst.SCORE.astype(float).is_monotonic_decreasing
            and p2.money(lst.TOTALAMOUNTSOLD).max() < 2e6,
        "nobody on the list was used to train or test": not set(lst.CIK) & set(trained),
        "funding table covers 2016 to 2024 once each": f.year.tolist() == list(range(2016, 2025)),
    }
    for name, ok in checks.items():
        print("PASS" if ok else "FAIL", name)
    print(f"{sum(map(bool, checks.values()))} of {len(checks)} passed")
    sys.exit(not all(checks.values()))


if __name__ == "__main__":
    main()
