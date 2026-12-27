"""Checks the Phase 9 answers a second way.  Usage: python tests/test_phase9.py

Counts again from the raw SEC files with plain Python, using the separate reader in
test_phase8.py. It shares no counting code with phase9_quick_second_filings.py."""
import csv
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

from test_phase8 import later, read

ROOT = Path(__file__).resolve().parent.parent


def main():
    paths = [next((ROOT / "data" / "raw").glob(f"{y}q{n}_d*.zip"))
             for y in range(2016, 2027) for n in range(1, 5) if (y, n) <= (2026, 3)]
    history = defaultdict(list)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for part in pool.map(read, paths):
            for cik, filed, sale in part:
                history[cik].append((filed, sale))
    with open(ROOT / "data" / "phase9_answers.csv", newline="") as f:
        saved = list(csv.DictReader(f))
    with open(ROOT / "data" / "phase3_test_scores.csv", newline="") as f:
        score = {r["ACCESSIONNUMBER"]: float(r["basic_model"]) for r in csv.DictReader(f)}
    wrong, quick, kept, test = 0, {30: 0, 60: 0, 90: 0}, 0, []
    for r in saved:
        start = date.fromisoformat(r["FILED"][:10])
        waits = sorted((filed - start).days for filed, sale in history[int(r["CIK"])]
                       if sale > start and start <= filed <= later(start, 2))
        first, after = waits[0] if waits else None, any(w > 90 for w in waits)
        said = float(r["FIRST_WAIT"]) if r["FIRST_WAIT"] else None
        wrong += (bool(waits), first, after) != (r["ORIGINAL"] == "1", said, r["AFTER_90"] == "1")
        if start.year in (2022, 2023):
            for n in quick:
                quick[n] += first is not None and first <= n
            kept += after
            test.append((score[r["ACCESSIONNUMBER"]], bool(waits), after, first is not None and first <= 90))
    print(f"Recounted {len(saved):,} startups from {len(paths)} raw files. Answers that disagree: {wrong}")
    test.sort(key=lambda x: -x[0])
    one = [x for x in test if not x[3]]
    top = lambda rows, col: sum(x[col] for x in rows[:round(len(rows) * .10)])
    text = (ROOT / "reports" / "phase9_quick_second_filings.txt").read_text(encoding="utf-8")
    row = re.search(r"^Basic model, top 10%.*$", text, re.M)[0]
    qci = [f for f, s in history[2144112] if s > date(2026, 7, 14) and f > date(2026, 7, 14)]
    checks = {
        "every startup's answer and waiting time agrees": wrong == 0,
        "15, 29 and 48 of the test group within 30, 60 and 90 days": list(quick.values()) == [15, 29, 48],
        "632 test startups still count after day 90": kept == 632 and len(test) == 3061,
        "top 10% counted by hand: 90, 85 and 88 raised again": (top(test, 1), top(one, 1), top(test, 2)) == (90, 85, 88)
        and all(x in row for x in ("90 of 306", "85 of 301", "88 of 306")),
        "Quick Custom Intelligence filed again 28 days later": [(f - date(2026, 7, 14)).days for f in qci] == [28]}
    for what, ok in checks.items():
        print("PASS" if ok else "FAIL", what)
    print(f"{sum(checks.values())} of {len(checks)} passed")
    sys.exit(not all(checks.values()))


if __name__ == "__main__":
    main()
