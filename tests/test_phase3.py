"""Checks that Phase 3 can't see the future.  Usage: python tests/test_phase3.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import features  # noqa: E402
import phase3_model as p3  # noqa: E402

d, X, y = p3.load(2016, 2019)
fake = d.copy()
for c in d.columns:
    if c not in features.ALLOWED:
        fake[c] = "changed"
rng = np.random.default_rng(1)
p = np.round(rng.random(1000), 1)
t = pd.Series((rng.random(1000) < 0.3).astype(int))
checks = {
    "no future or name column is allowed": not any(
        c.startswith("NEXT") or c in ("RAISED_AGAIN", "ENTITYNAME", "CIK", "SOURCE")
        for c in features.ALLOWED),
    "changing future columns leaves inputs identical": features.build(fake).equals(X),
    "training stops at 2019": d.FILED.max() < "2020-01-01",
    "training answers known before the test starts":
        pd.to_datetime(d.FILED).max() + pd.DateOffset(months=24) < pd.Timestamp("2022-01-01"),
    "no company is in both training and test": not set(d.CIK) & set(p3.load(2022, 2023)[0].CIK),
    "no infinite inputs": not np.isinf(X.select_dtypes("number")).any().any(),
    "every state is grouped": set(X.state) <= {*features.BIG_STATES, "other US", "outside US"},
    "top 10% of a perfect score is all hits": p3.top_hit_rate(t, t.to_numpy(float)) == 1,
    "top 10% with all ties equals the average": np.isclose(
        p3.top_hit_rate(t, np.zeros(1000)), t.mean()),
}
for name, ok in checks.items():
    print("PASS" if ok else "FAIL", name)
print(f"{sum(checks.values())} of {len(checks)} passed")
sys.exit(not all(checks.values()))
