# ruff: noqa: E501
"""Fake-team checks for the three "who moved" rows (RULES.md), on 2025: CC_NEW=2025 python .../fake_movers.py

Each shuffles who got which team (or which partner), 2000 times. It takes the case tables from rebuild2.py.
"""

import numpy as np
import rebuild2 as B

rng = np.random.default_rng(321)
seen = []
real_ls, real_corr = B.ls, np.corrcoef
B.ls = lambda y, *x, w=None: (seen.append((np.asarray(y, float), [np.asarray(a, float) for a in x], w)), real_ls(y, *x, w=w))[1]


def say(row, what, real, draws):
    d = np.asarray(draws)
    print(f"{row}: {what}; real {real:+.3f}, fake mean {d.mean():+.3f}, 90% {np.quantile(d, 0.05):+.3f} to {np.quantile(d, 0.95):+.3f}; at or above the real one in {np.mean(d >= real):.0%}")


real, _ = B.H299()
y, (mates, own), _ = seen[-1]
say("H299", "movers given another mover's new team", real, [real_ls(y, rng.permutation(mates), own)[1] for _ in range(2000)])

real, _ = B.H309()
y, (v, other), w = seen[-1]
say("H309", "movers given another passer's earlier rate", real, [real_ls(y, rng.permutation(v), other, w=w)[1] for _ in range(2000)])

pairs = []
np.corrcoef = lambda a, b: (pairs.append((np.asarray(a, float), np.asarray(b, float))), real_corr(a, b))[1]
real, _ = B.H321()
np.corrcoef = real_corr
(a, a2), (b, b2) = pairs[-2], pairs[-1]  # the coach kept, then the passer kept
say("H321", "next-season partners shuffled in both groups", real, [real_corr(a, rng.permutation(a2))[0, 1] - real_corr(b, rng.permutation(b2))[0, 1] for _ in range(2000)])
