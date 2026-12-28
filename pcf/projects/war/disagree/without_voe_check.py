# ruff: noqa: E501
"""I1593 rebuilt with no code shared with `without_voe.py` or the package: numpy fits on the saved
unit-games (`without_voe.py --save`) and version 7's saved forecasts.

    python projects/war/disagree/without_voe_check.py <units.parquet>
"""

import os
import sys

import numpy as np
import pandas as pd

V7 = "2793e2786d7645f1a76142f18ca3629c"
saved = pd.read_parquet(f"{os.environ['PCF_DATA_DIR']}/outputs/war/{V7}/units.parquet")
u = pd.read_parquet(sys.argv[1])


def own(cols):
    """Each season 2018-2024 forecast by least squares on the seasons before."""
    X = np.c_[np.ones(len(u)), u.side == "o", u[cols].to_numpy()].astype(float)
    y, out = u.uvg.to_numpy(), np.full(len(u), np.nan)
    for s in range(2018, 2025):
        tr, te = (u.season < s).to_numpy(), (u.season == s).to_numpy()
        out[te] = X[te] @ np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
    return out


def with_opponent(f):
    """Defenses only: refit on the other offense's forecast and (2020 on) its quarterback."""
    d = u.assign(own=f)[lambda d: d.own.notna()]
    off = d[d.side == "o"][["game_id", "team", "own", "qb"]].rename(columns={"team": "other", "own": "opp", "qb": "opp_qb"})
    x = d[d.side == "d"].merge(off, on="game_id", how="left")
    x = x[x.other != x.team].reset_index(drop=True)
    final = x.own.to_numpy().copy()
    for s in range(2019, 2025):
        cols = ["own", "opp"] + (["opp_qb"] if s >= 2020 else [])
        X = np.c_[np.ones(len(x)), x[cols].fillna(0).to_numpy()]
        ok = x.opp.notna().to_numpy()
        tr, te = ok & (x.season < s).to_numpy(), ok & (x.season == s).to_numpy()
        final[te] = X[te] @ np.linalg.lstsq(X[tr], x.uvg.to_numpy()[tr], rcond=None)[0]
    res = d.assign(f=d.own)
    for k, v in zip(zip(x.game_id, x.team), final, strict=True):
        res.loc[(res.game_id == k[0]) & (res.team == k[1]) & (res.side == "d"), "f"] = v
    return res[["game_id", "team", "side", "season", "week", "uvg", "own", "f"]]


cols = ["uv0", "std", "Pv", "Pg", "P820", "Pgu", "qb"]
a, b = with_opponent(own(cols)), with_opponent(own([c for c in cols if c != "Pv"]))
m = a.merge(saved[["game_id", "team", "side", "mean"]], on=["game_id", "team", "side"])
print("version 7 rebuilt, largest gap:", float((m.f - m["mean"]).abs().max()))
j = a.merge(b[["game_id", "team", "side", "own", "f"]], on=["game_id", "team", "side"], suffixes=("_a", "_b"))
j = j[j.season >= 2020]
rng = np.random.default_rng(11)
for label, side in (("offense", ["o"]), ("defense", ["d"]), ("both", ["o", "d"])):
    for what, pa, pb in (("final", "f_a", "f_b"), ("unit alone", "own_a", "own_b")):
        q = j[j.side.isin(side)]
        e = q.assign(a=(q.uvg - q[pa]) ** 2, b=(q.uvg - q[pb]) ** 2)
        for unit in (["team"], ["season", "week"]):
            g = e.groupby(unit)[["a", "b"]].sum().to_numpy()
            pick = rng.integers(0, len(g), (4000, len(g)))
            lo, hi = np.quantile(1 - g[pick, 1].sum(1) / g[pick, 0].sum(1), [0.05, 0.95])
            print(f"{label}, {what}, by {'+'.join(unit)}: {100 * (1 - g[:, 1].sum() / g[:, 0].sum()):+.3f}% (90% {100 * lo:+.3f} to {100 * hi:+.3f})")
