# ruff: noqa: E501, E731
"""WAR version 6 rebuilt apart from war.opponent, from version 5's saved units.

PCF_DATA_DIR=... python projects/war/opponent/build_check.py <version 6 run id>
"""

import os
import sys
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
OUT = Path(os.environ["PCF_DATA_DIR"]) / "outputs" / "war"
V5 = OUT / "d846b05cdf274a33af1d2236ceb404b1"
V6 = OUT / sys.argv[1]
K = ["game_id", "team", "side"]

# one row a unit-game, the opponent found through the game
games: dict = {}
for r in pl.read_parquet(V5 / "units.parquet").iter_rows(named=True):
    games.setdefault(r["game_id"], {})[(r["team"], r["side"])] = r
rows = []
for g, units in games.items():
    teams = sorted({t for t, _ in units})
    assert len(teams) == 2 and len(units) == 4, g
    for me, you in (teams, teams[::-1]):
        for side, other in (("o", "d"), ("d", "o")):
            m, p = units[(me, side)], units[(you, other)]
            rows.append(dict(game_id=g, team=me, side=side, season=m["season"], week=m["week"], y=m["actual"],
                             own=m["mean"], opp=p["mean"], oqb=p["qb"] if side == "d" else 0.0,
                             q10=m["q10"], q90=m["q90"]))  # fmt: skip
x = pl.DataFrame(rows).sort("season", "week", "game_id", "team", "side")
S, A, Y = x["season"].to_numpy(), x["side"].to_numpy(), x["y"].to_numpy()
own, opp, oqb = (x[k].to_numpy() for k in ("own", "opp", "oqb"))


def solve(cols, tr, te):
    """Fit on `tr` by the normal equations: the forecast for `te` and the training misses."""
    X = np.column_stack([np.ones(len(Y)), *cols])
    b = np.linalg.solve(X[tr].T @ X[tr], X[tr].T @ Y[tr])
    return X[te] @ b, Y[tr] - X[tr] @ b


def step(opp_, oqb_, with_qb=True, refit_only=False, y_from=None):
    mean, lo, hi = own.copy(), x["q10"].to_numpy().copy(), x["q90"].to_numpy().copy()
    for a in "od":
        for s in range(2019, 2025):
            tr, te = (A == a) & (S < s), (A == a) & (S == s)
            cols = [own] if refit_only else [own, opp_] + ([oqb_] if a == "d" and s >= 2020 and with_qb else [])
            mean[te], miss = solve(cols, tr, te)
            lo[te], hi[te] = mean[te] + np.quantile(miss, 0.1), mean[te] + np.quantile(miss, 0.9)
    return mean, lo, hi


def gain(base, new, q, draws=2000):
    week = np.unique(S[q] * 100 + x["week"].to_numpy()[q], return_inverse=True)[1]
    a, b = np.bincount(week, (Y - base)[q] ** 2), np.bincount(week, (Y - new)[q] ** 2)
    pick = np.random.default_rng(5).integers(0, len(a), (draws, len(a)))
    lo, hi = np.quantile(100 * (1 - b[pick].sum(1) / a[pick].sum(1)), [0.05, 0.95])
    return f"{100 * (1 - b.sum() / a.sum()):+.2f} ({lo:+.2f} to {hi:+.2f})"


mean, lo, hi = step(opp, oqb)
saved = pl.read_parquet(V6 / "units.parquet")
j = x.with_columns(m=pl.Series(mean), lo=pl.Series(lo), hi=pl.Series(hi)).join(saved, on=K, suffix="_6")
assert j.height == saved.height == len(Y)
print("largest difference from the saved run:", {k: float((j[a] - j[b]).abs().max()) for k, a, b in (("mean", "m", "mean"), ("q10", "lo", "q10_6"), ("q90", "hi", "q90_6"), ("own", "own_6", "own"), ("opp", "opp_6", "opp"))})

noqb, refit = step(opp, oqb, with_qb=False)[0], step(opp, oqb, refit_only=True)[0]
spans = [(str(s), S == s) for s in range(2018, 2025)] + [("2021-2024", S >= 2021), ("2019-2024", S >= 2019)]
for title, base, new in (
    ("version 6 against version 5", own, mean),
    ("version 5 refitted alone against version 5 (the study's baseline)", own, refit),
    ("version 6 against that baseline (the study's +5.4% is this, opponent only)", refit, mean),
    ("the opponent alone against the baseline", refit, noqb),
    ("the opposing quarterback on top (defense)", noqb, mean),
):
    print(f"\n{title}, % of squared error removed (90%, season-weeks)")
    for lab, q in spans:
        print(f"  {lab}: " + "; ".join(f"{n} {gain(base, new, q & m)}" for n, m in (("both", A != ""), ("offense", A == "o"), ("defense", A == "d"))))

late = S >= 2021
rng = np.random.default_rng(11)


def mixed(v, q):
    w = v.copy()
    for s in range(2018, 2025):
        i = np.flatnonzero((S == s) & q)
        w[i] = w[rng.permutation(i)]
    return w


total = lambda base, new, q: 100 * (1 - ((Y - new)[q] ** 2).sum() / ((Y - base)[q] ** 2).sum())
real = total(noqb, mean, late & (A == "d"))
null = [total(noqb, step(opp, mixed(oqb, A == "d"))[0], late & (A == "d")) for _ in range(19)]
print(f"\nonly the opposing quarterback shuffled, defense 2021-2024: best {max(null):+.2f}%; real {real:+.2f}% beats {sum(real > n for n in null)} of 19")

later = np.where(S >= 2022, Y + 3.0, Y)
keep, Y = Y, later
moved = step(opp, oqb)[0]
Y = keep
print("results from 2022 on changed by +3: largest change to a forecast up to 2022:", float(np.abs(moved - mean)[S <= 2022].max()))

print("\nq10 to q90 holds, by season and side")
inside = (Y >= lo) & (Y <= hi)
for s in range(2018, 2025):
    print(f"  {s}: offense {inside[(S == s) & (A == 'o')].mean():.1%}, defense {inside[(S == s) & (A == 'd')].mean():.1%}")
print(f"  all: offense {inside[A == 'o'].mean():.1%}, defense {inside[A == 'd'].mean():.1%}, both {inside.mean():.1%}")
