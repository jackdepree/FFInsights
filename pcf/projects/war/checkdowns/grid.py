# ruff: noqa: E501
"""Shown after the answer, deciding nothing: the gain at every size and discount, over the scored pairs."""
import numpy as np

import charge as H

m, mats = H.build()
a = H.arrays(H.pairs(m))
mask = np.isin(a["season"], H.SCORED)
W = H.boot_weights(2000)
for within in (True, False):
    print("\nteam rate taken off" if within else "\nraw charge")
    print("  c \\ d " + "".join(f"{d:>9}" for d in H.DS))
    for k in H.CS[1:]:
        row = [H.gain(a, a["z_today"], H.charged(a, k, d, within), a["z_today_n"], H.charged(a, k, d, within, "_n"), mask) for d in H.DS]
        print(f"  {k:<6}" + "".join(f"{v:+9.4f}" for v in row))
    for k in (1, 4):
        x0, y0 = H.charged(a, k, 0, within), H.charged(a, k, 0, within, "_n")
        for d in (0.5, 1):
            t = H.rng90(a, x0, H.charged(a, k, d, within), y0, H.charged(a, k, d, within, "_n"), mask, W)
            print(f"  discount {d} against 0 at c = {k}: {H.f(t)}")
fast = sum((cd & fa).sum() for _, cd, fa, _ in mats.values())
total = sum(cd.sum() for _, cd, _, _ in mats.values())
print(f"\ncheckdowns charged {total}, under fast pressure {fast} ({fast / total:.1%})")
for k, s in (("raw", ""), ("within", "w")):
    ka, kb = ("z_a", "z_b") if k == "raw" else ("z_aw", "z_bw")
    X = a[ka] + a[kb]
    print(f"{k}: sd of the charge rate / sd of rating {X[mask].std() / a['z_today'][mask].std():.3f}; correlation with the same season's rating {np.corrcoef(X[mask], a['z_today'][mask])[0, 1]:+.3f}; with next season's {np.corrcoef(X[mask], a['z_today_n'][mask])[0, 1]:+.3f}")
