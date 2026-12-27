# ruff: noqa: E501, E731
"""WAR version 6 rebuilt apart from war.opponent, from version 5's saved files, and the rechecks:
offenses row by row against version 5, player values, coverage, and a game margin from both sides.

PCF_DATA_DIR=... PYTHONPATH=src python projects/war/opponent/build_check.py <version 6 run id>
"""

import os
import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.war import data as D  # games, margins, spreads
from pcf.experts.war import seat as SEAT  # the timing check only

c = pl.col
OUT = Path(os.environ["PCF_DATA_DIR"]) / "outputs" / "war"
V5 = OUT / "d846b05cdf274a33af1d2236ceb404b1"
V6 = OUT / sys.argv[1]
K = ["game_id", "team", "side"]
v5, v6 = (pl.read_parquet(p / "units.parquet") for p in (V5, V6))

# one row a unit-game, the opponent found through the game
games: dict = {}
for r in v5.iter_rows(named=True):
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
                             q10=m["q10"], q50=m["q50"], q90=m["q90"]))  # fmt: skip
x = pl.DataFrame(rows).sort("season", "week", "game_id", "team", "side")
S, A, Y = x["season"].to_numpy(), x["side"].to_numpy(), x["y"].to_numpy()
own, opp, oqb = (x[k].to_numpy() for k in ("own", "opp", "oqb"))


def step(opp_, oqb_, sides="d"):
    """The step by the normal equations on `sides`; everything else is version 5's."""
    new = {k: own.copy() if k == "mean" else x[k].to_numpy().copy() for k in ("mean", "q10", "q50", "q90")}
    for a in sides:
        for s in range(2019, 2025):
            tr, te = (A == a) & (S < s), (A == a) & (S == s)
            X = np.column_stack([np.ones(len(Y)), own, opp_] + ([oqb_] if a == "d" and s >= 2020 else []))
            b = np.linalg.solve(X[tr].T @ X[tr], X[tr].T @ Y[tr])
            new["mean"][te] = X[te] @ b
            for name, level in (("q10", 0.1), ("q50", 0.5), ("q90", 0.9)):
                new[name][te] = new["mean"][te] + np.quantile(Y[tr] - X[tr] @ b, level)
    return new


def gain(err_base, err_new, q, weeks, draws=2000, seed=5):
    """% of squared error removed, season-weeks resampled: (point, 5%, 95%)."""
    w = np.unique(weeks[q], return_inverse=True)[1]
    a, b = np.bincount(w, err_base[q] ** 2), np.bincount(w, err_new[q] ** 2)
    pick = np.random.default_rng(seed).integers(0, len(a), (draws, len(a)))
    lo, hi = np.quantile(100 * (1 - b[pick].sum(1) / a[pick].sum(1)), [0.05, 0.95])
    return f"{100 * (1 - b.sum() / a.sum()):+.2f} ({lo:+.2f} to {hi:+.2f})"


new = step(opp, oqb)
week = S * 100 + x["week"].to_numpy()
j = x.with_columns([pl.Series(f"r_{k}", v) for k, v in new.items()]).join(v6, on=K, suffix="_6", validate="1:1")
assert j.height == v6.height == len(Y)
print("rebuild, largest difference from the saved run:", {k: float((j[f"r_{k}"] - j[f"{k}_6" if k != "mean" else "mean"]).abs().max()) for k in new})

# every column of version 5's unit-games against version 6's, row by row
both = v5.join(v6, on=K, suffix="_6", validate="1:1")
assert both.height == v5.height == v6.height
print(f"\nversion 6 against version 5, row by row ({both.height:,} unit-games)")
labels = {"model", "model_version", "run_id"}
for side in "od":
    part = both.filter(c("side") == side)
    far, differ = {}, []
    for k in v5.columns:
        if k in K or k in labels:
            continue
        a, b = part[k], part[f"{k}_6"]
        if a.dtype.is_float():
            assert (a.is_null() == b.is_null()).all(), k
            far[k] = float((a - b).abs().max() or 0.0)
        elif not a.equals(b):
            differ.append(k)
    moved = {k: v for k, v in far.items() if v > 1e-9}
    print(f"  side {side}: {part.height:,} rows; non-number columns that differ: {differ}; largest number difference "
          f"{max(v for k, v in far.items() if k not in moved):.1e}" + (f"; moved: { {k: round(v, 4) for k, v in moved.items()} }" if moved else "; no column moved"))
    print(f"    own against mean: {float((part['own'] - part['mean_6']).abs().max()):.1e}" if side == "o" else "    (defense: mean, q10, q50, q90 are meant to move)")

for f in ("history", "board", "multipliers"):
    a, b = (pl.read_parquet(p / f"{f}.parquet") for p in (V5, V6))
    drop = [k for k in labels if k in a.columns]
    a, b = a.drop(drop), b.drop(drop)
    keys = [k for k in a.columns if not a[k].dtype.is_float()]
    a, b = a.sort(keys, maintain_order=True), b.sort(keys, maintain_order=True)
    assert a.columns == b.columns and a.select(keys).equals(b.select(keys)), f
    worst = max(float((a[k] - b[k]).abs().max() or 0.0) for k in a.columns if a[k].dtype.is_float())
    print(f"{f}: {a.height:,} rows, non-number columns identical, largest number difference {worst:.1e}")

print("\nunit forecasts against version 5, % of squared error removed (90%, season-weeks)")
spans = [(str(s), S == s) for s in range(2018, 2025)] + [("2021-2024", S >= 2021)]
for lab, q in spans:
    print(f"  {lab}: " + "; ".join(f"{n} {gain(Y - own, Y - new['mean'], q & m, week)}" for n, m in (("both", A != ""), ("offense", A == "o"), ("defense", A == "d"))))

d21 = (S >= 2021) & (A == "d")
game = np.unique(x["game_id"].to_numpy(), return_inverse=True)[1]
print("defense 2021-2024 under other resampling:")
for lab, cl, seed in (("season-weeks, seed 1", week, 1), ("games", game, 5), ("unit-games", np.arange(len(Y)), 5)):
    print(f"  {lab}: {gain(Y - own, Y - new['mean'], d21, cl, seed=seed)}")

print("\nq10 to q90 holds (80% meant): version 5 -> version 6")
for s in [*range(2018, 2025), None]:
    q = np.ones(len(Y), bool) if s is None else S == s
    out = []
    for n, a in (("offense", "o"), ("defense", "d")):
        m = q & (A == a)
        h = [((Y >= lo) & (Y <= hi))[m].mean() for lo, hi in ((x["q10"].to_numpy(), x["q90"].to_numpy()), (new["q10"], new["q90"]))]
        out.append(f"{n} {h[0]:.1%} -> {h[1]:.1%}")
    print(f"  {s or 'all'}: " + ", ".join(out))

# a game margin from both sides: the home team's two units less the away team's two
g = D.frames().games.filter((c("game_type") == "REG") & c("home")).select("game_id", "season", "week", "team", "opponent", "margin", "spread")


def edge(values):
    u = x.select(K).with_columns(v=pl.Series(values)).group_by("game_id", "team").agg(e=c("v").sum())
    return g.join(u, on=["game_id", "team"]).join(u.rename({"team": "opponent", "e": "other"}), on=["game_id", "opponent"]).with_columns(edge=c("e") - c("other")).sort("game_id")


E = {"version 5": edge(own), "version 6": edge(new["mean"]), "both sides (dropped)": edge(step(opp, oqb, "od")["mean"])}
base = E["version 5"].drop_nulls(["margin", "spread"])
ids = base["game_id"]
gs, gw, margin, spread = base["season"].to_numpy(), base["season"].to_numpy() * 100 + base["week"].to_numpy(), base["margin"].to_numpy().astype(float), base["spread"].to_numpy().astype(float)


def margin_errors(t, extra=()):
    """Walk-forward misses of margin on the edge (and `extra`), fitted on earlier seasons."""
    e = t.filter(c("game_id").is_in(ids.implode())).sort("game_id")["edge"].to_numpy()
    X = np.column_stack([np.ones(len(e)), e, *extra])
    miss = np.full(len(e), np.nan)
    for s in range(2019, 2025):
        tr, te = gs < s, gs == s
        miss[te] = margin[te] - X[te] @ np.linalg.lstsq(X[tr], margin[tr], rcond=None)[0]
    return miss


for title, extra in (("the edge alone", ()), ("the edge beside the spread", (spread,))):
    ref = margin_errors(E["version 5"], extra)
    print(f"\ngame margin from {title}, against version 5's, % of squared error removed (90%, season-weeks)")
    for k, t in E.items():
        m = margin_errors(t, extra)
        for lab, q in (("2019-2024", gs >= 2019), ("2021-2024", gs >= 2021)):
            rmse = float(np.sqrt(np.mean(m[q] ** 2)))
            print(f"  {k}, {lab} ({q.sum():,} games): RMSE {rmse:.3f} points; {gain(ref, m, q, gw)}")
    if not extra:
        for k, t in E.items():
            m = margin_errors(t)
            print(f"  {k} by season: " + ", ".join(f"{s} {100 * (1 - (m[gs == s] ** 2).sum() / (ref[gs == s] ** 2).sum()):+.2f}" for s in range(2019, 2025)))

# live inputs: known before kickoff
later = np.where(S >= 2022, Y + 3.0, Y)
keep, Y = Y, later
moved = step(opp, oqb)["mean"]
Y = keep
print("\nresults from 2022 on changed by +3: largest change to a forecast up to 2022:", float(np.abs(moved - new["mean"])[S <= 2022].max()))

got = SEAT.inputs(2018, 2024)
ko = D.frames().games.filter(c("home")).select("game_id", "kickoff")
m = got["moments"].join(ko, on="game_id")
val = got["values"].join(ko, on="game_id")  # each made from earlier games, stamped at kickoff (qb-talent history)
print(f"the expected starter is read before kickoff in {int((m['moment'] < m['kickoff']).sum()):,} of {m.height:,} games")
print(f"the quarterback value rows are stamped at their own game's kickoff or before: {int((val['as_of'] <= val['kickoff']).sum()):,} of {val.height:,}; before it: {int((val['as_of'] < val['kickoff']).sum()):,}")
seat = SEAT.seats(2018, 2024).select("game_id", "team", "qb")
o = v6.filter(c("side") == "o").join(seat, on=["game_id", "team"], suffix="_s")
print(f"the offense's qb column is that seat value: {o.height:,} rows, largest difference {float((o['qb'] - o['qb_s']).abs().max()):.1e}")
print("every forecast is dated before kickoff:", bool((v6.join(ko, on="game_id").select((c("as_of") < c("kickoff")).all()).item())) if "as_of" in v6.columns else "no as_of column")
