# ruff: noqa: E501
"""A SECOND LOOK, run after the results (not in RULES.md): the converted WAR gaps have extreme
values for backs and receivers, so the same test on the rank order of the raw rating gap, for the
job-model pairs that opened. No planted check of its own. `python projects/war/onoff/second_look.py > .../second_look.txt`"""

import numpy as np
from judge import SIGN, Z90, Design
from scipy.stats import norm

OPEN = {"rush": ["voe", "war"], "receiver": ["voe", "war"], "back": ["war"], "rund": ["war"]}


def ranks(D: Design, vec: np.ndarray) -> np.ndarray:
    raw = D.G @ vec
    out = np.zeros_like(raw)
    for s in np.unique(D.season):
        m = D.season == s
        out[m] = norm.ppf((raw[m].argsort().argsort() + 0.5) / m.sum())
    return SIGN[D.base] * out / out.std()


for job, models in OPEN.items():
    D = Design("main", job, "y")
    for model in models:
        got = D.one(ranks(D, D.vector(model)))
        # the same shuffles as judge.py
        rng = np.random.default_rng(11)
        base, null = D.vector(model), []
        groups = [np.flatnonzero(D.idseason == s) for s in np.unique(D.idseason)]
        for _ in range(200):
            v = base.copy()
            for ix in groups:
                v[ix] = base[rng.permutation(ix)]
            null.append(D.one(ranks(D, v))["b"])
        se = max(got["se"], float(np.std(null)))
        print(f"{job} {model}, per spread of rank gap: {got['b']:+.4f} (90% {got['b'] - Z90 * se:+.4f} to {got['b'] + Z90 * se:+.4f})")
