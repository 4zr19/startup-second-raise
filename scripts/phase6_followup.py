"""Phase 6, step 3: two follow-up questions asked AFTER seeing the 2024 result.
They help explain it. They can't be used as a new test.
Usage: python scripts/phase6_followup.py"""
import numpy as np

import phase3_model as p3
import phase6_model as m6
from phase4_results import auc

_, X, y = m6.load(2016, 2021)
early = m6.load(2016, 2019)
_, Z, yt = m6.load(2024, 2024)
yt = yt.to_numpy()


def gap(a, b):
    rng = np.random.default_rng(0)
    draws = [rng.integers(0, len(yt), len(yt)) for _ in range(1000)]
    lo, hi = np.percentile([auc(yt[i], a[i]) - auc(yt[i], b[i]) for i in draws], [2.5, 97.5])
    return f"{auc(yt, a) - auc(yt, b):+.3f} (likely range {lo:+.3f} to {hi:+.3f})"


print("1. Was the 2024 gain just from the more cautious setting (1000 instead of 100)?")
s = {(b, a): p3.basic(a).fit(m6.columns(X, bl), y).score(m6.columns(Z, bl))
     for b, bl in (("old facts", []), ("+ people", ["people"])) for a in (100, 1000)}
for (b, a), p in s.items():
    print(f"   {b:10s} setting {a:5d}: {auc(yt, p):.3f}")
for a in (100, 1000):
    print(f"   gain from people facts at setting {a}: {gap(s['+ people', a], s['old facts', a])}")

print("\n2. Did the unchanged Phase 3 model beat the simple rule on 2024?")
old = p3.basic(100).fit(m6.columns(early[1], []), early[2]).score(m6.columns(Z, []))
rule = p3.OneFactRule("investors").fit(early[1], early[2]).score(Z)
print(f"   Phase 3 model {auc(yt, old):.3f}, Phase 3 simple rule {auc(yt, rule):.3f}, "
      f"gap {gap(old, rule)}")
print(f"   top 10%: model {p3.top_hit_rate(yt, old):.1%}, rule {p3.top_hit_rate(yt, rule):.1%}, "
      f"everyone {yt.mean():.1%}")

print("\n3. Raise-again rate by number of outside directors")
for name, (d, W, w) in {"2016-2021": m6.load(2016, 2021), "2022-2023": m6.load(2022, 2023),
                        "2024": m6.load(2024, 2024)}.items():
    n = d.outside_directors.astype(int).clip(upper=2)
    print(f"   {name}: " + ", ".join(f"{k}{'+' if k == 2 else ''}: {w[n == k].mean():.1%} "
                                     f"of {(n == k).sum():,}" for k in range(3)))
