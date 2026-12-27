# ruff: noqa: E501
"""The planted check for H386 and H387 (RULES.md). Uses the real plays' labels and the residuals
shuffled, so no real link is read. python projects/war/checkdowns/plant_splits.py [weighted]"""
import sys

import numpy as np

import common as C

SPLITS = {
    "screen": {"CEO": (54, 33, 13), "Claude": (55, 30, 15), "even": (1, 1, 1), "half": (2, 1, 1)},
    "D1": {"CEO": (13, 60, 27), "Claude": (35, 30, 35), "even": (1, 1, 1), "half": (1, 2, 1)},
}
OWNER = {"screen": 0, "D1": 1}
DRAWS = 300
weighted = "weighted" in sys.argv
d = C.dropbacks()
rng = np.random.default_rng(7)

for kind, splits in SPLITS.items():
    x, r, F = C.setup(d, kind)
    w = C.busy_weights(x) if weighted else None
    keys = [np.unique(x[k].to_numpy(), return_inverse=True)[1] for k in ("posteam", "receiver_player_id", "passer_player_id")]
    var = r.var()
    print(f"\n{kind}: {len(x)} plays, {keys[1].max() + 1} backs, {keys[2].max() + 1} quarterbacks, sd of residual {r.std():.3f}; weighted {weighted}")
    for frac in (0.02, 0.01, 0.04):
        for name, sp in splits.items():
            if frac != 0.02 and name not in ("CEO", "Claude"):
                continue
            v = np.array(sp) / sum(sp) * frac * var
            calls = []
            for _ in range(DRAWS):
                y = rng.permutation(r) * np.sqrt(1 - frac)
                for k, vk in zip(keys, v):
                    y = y + rng.normal(0, np.sqrt(vk), k.max() + 1)[k]
                est, cov, _ = F.jackknife(*F.sums(y, w))
                calls.append(C.decide(est, cov, OWNER[kind])["call"])
            calls = np.array(calls)
            print(f"  carried {frac:.0%} planted {name:7s} {np.round(v / v.sum(), 2)}: held {np.mean(calls == 'held'):.2f}  failed {np.mean(calls == 'failed'):.2f}", flush=True)
