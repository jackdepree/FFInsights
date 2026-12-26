"""The deciding numbers rebuilt from a game table (one row a game and side), with earlier seasons beside them."""

import glob
import os

import numpy as np
import polars as pl

f = glob.glob(os.environ["PCF_DATA_DIR"] + "/outputs/war/d846b05c*/units.parquet")[0]
games = {}
for r in pl.read_parquet(f).iter_rows(named=True):
    games.setdefault(r["game_id"], {})[(r["team"], r["side"])] = r
rows = []
for g in games.values():
    a, b = sorted({t for t, _ in g})
    for me, you in ((a, b), (b, a)):
        for side, other in (("o", "d"), ("d", "o")):
            m, p = g[(me, side)], g[(you, other)]
            rows.append((m["season"], side == "d", m["actual"], m["mean"], p["mean"], p["qb"] or 0.0))
Z = np.array(rows, float)


def sse(side, year, k):
    """Out-of-season squared error with the first k columns, by the normal equations."""
    tr, te = Z[(Z[:, 1] == side) & (Z[:, 0] < year)], Z[(Z[:, 1] == side) & (Z[:, 0] == year)]
    X = lambda q: np.c_[np.ones(len(q)), q[:, 3 : 3 + k]]  # noqa: E731
    b = np.linalg.solve(X(tr).T @ X(tr), X(tr).T @ tr[:, 2])
    return ((te[:, 2] - X(te) @ b) ** 2).sum()


def gain(ys, sides, k0, k1):
    e = [[sse(s, y, k) for y in ys for s in sides] for k in (k0, k1)]
    return round(100 * (1 - sum(e[1]) / sum(e[0])), 2)


for name, ys in (("2021-2024", range(2021, 2025)), ("2019", [2019]), ("2020", [2020])):
    print(name, "opponent, both sides", gain(ys, (0, 1), 1, 2), "offense", gain(ys, (0,), 1, 2), "defense", gain(ys, (1,), 1, 2), "| opposing QB, defense", gain(ys, (1,), 2, 3))
