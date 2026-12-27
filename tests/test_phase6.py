"""Checks that the Phase 6 facts can't see the future.  Usage: python tests/test_phase6.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import phase6_data as p6  # noqa: E402
import phase6_model as m6  # noqa: E402

rng = np.random.default_rng(0)
days = pd.date_range("2014-01-01", "2020-12-31")
notices = pd.Series(rng.choice(days, 4000))
cohort = pd.DataFrame({"FILED": rng.choice(days, 3000)})
cohort["NEXT_FILED"] = cohort.FILED + pd.to_timedelta(rng.integers(5, 730, 3000), "D")
cohort.loc[rng.random(3000) < .6, "NEXT_FILED"] = pd.NaT
t = pd.Timestamp("2018-06-15")
before = p6.market([t], notices, cohort)

# Wipe out everything that happened on or after day t. The answer must not move.
past = cohort[cohort.FILED < t].copy()
past.loc[past.NEXT_FILED >= t, "NEXT_FILED"] = pd.NaT
after = p6.market([t], notices[notices < t], past)

d, X, y = m6.load(2016, 2021)
fresh, _, _ = m6.load(2024, 2024)
x = p6.extras("2019q1")
new = sum(p6.BLOCKS.values(), [])
checks = {
    "market facts ignore everything on or after the filing date": before.equals(after),
    "learning years end before 2022": d.FILED.max() < "2022-01-01",
    "learning answers were known before 2024":
        pd.to_datetime(d.FILED).max() + pd.DateOffset(months=24) < pd.Timestamp("2024-01-01"),
    "every 2024 startup has had a full 24 months":
        pd.to_datetime(fresh.FILED).max() + pd.DateOffset(months=24) <= pd.Timestamp("2026-09-30"),
    "no 2024 startup was used for learning or earlier tests":
        not set(fresh.CIK) & set(m6.load(2016, 2023)[0].CIK),
    "no names or addresses are kept": set(x.columns) == {"ACCESSIONNUMBER", *p6.BLOCKS["people"],
                                                         *p6.BLOCKS["form"]},
    "directors never outnumber people listed": (x.directors <= x.people_listed).all(),
    "old-facts version has no new facts": not set(m6.columns(X, [])) & set(new),
    "no missing or infinite new facts": np.isfinite(X[new].to_numpy()).all(),
}
for name, ok in checks.items():
    print("PASS" if ok else "FAIL", name)
print(f"{sum(map(bool, checks.values()))} of {len(checks)} passed")
sys.exit(not all(checks.values()))
