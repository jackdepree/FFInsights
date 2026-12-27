# ruff: noqa: E501
"""A second build of I1541's ratings and ceiling, in pandas, sharing no code. Needs PCF_DATA_DIR and the first build's ratings file."""
import glob
import os
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse"
read = lambda kind, y, cols: pd.read_parquet(glob.glob(f"{D}/{kind}/season={y}/*.parquet")[0], columns=cols)  # noqa: E731

out = []
for y in range(2016, 2025):
    p = read("pbp", y, ["season_type", "week", "game_id", "play_id", "posteam", "defteam", "play_type", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "half_seconds_remaining", "posteam_timeouts_remaining", "shotgun", "no_huddle", "qb_scramble", "qb_kneel", "qb_spike", "two_point_attempt", "epa", "rusher_player_id", "receiver_player_id", "passer_player_id", "qb_dropback"])
    last = read("pbp", y - 1, ["season_type", "qb_dropback", "passer_player_id", "epa"])
    last = last[(last.season_type == "REG") & (last.qb_dropback == 1)].dropna().groupby("passer_player_id").epa.agg(["sum", "size"])
    now = p[(p.season_type == "REG") & (p.qb_dropback == 1)].dropna(subset=["passer_player_id", "epa"]).groupby(["passer_player_id", "week"]).epa.agg(["sum", "size"]).sort_index()
    before = now.groupby(level=0).cumsum() - now
    keys = pd.MultiIndex.from_frame(p[["passer_player_id", "week"]])
    old = last.reindex(p.passer_player_id).fillna(0).to_numpy()
    b = before.reindex(keys).to_numpy()
    w = np.minimum(old[:, 1], 200)
    p["qb"] = np.where(p.passer_player_id.notna(), (np.nan_to_num(b[:, 0]) + old[:, 0] / np.maximum(old[:, 1], 1) * w) / (np.nan_to_num(b[:, 1]) + w + 100), np.nan)
    p["qb"] = p.qb.fillna(p.groupby(["game_id", "posteam"]).qb.transform("mean"))
    p = p[(p.season_type == "REG") & p.play_type.isin(["run", "pass"]) & (p.qb_kneel == 0) & (p.qb_spike == 0) & p.down.notna() & p.epa.notna() & (p.two_point_attempt.fillna(0) == 0) & (p.qb_scramble == 0)]
    part = read("participation", y, ["nflverse_game_id", "play_id", "offense_personnel", "defenders_in_box"]).rename(columns={"nflverse_game_id": "game_id"})
    p = p.merge(part, on=["game_id", "play_id"], how="left")
    for k in ("RB", "TE", "WR"):
        p["n" + k] = p.offense_personnel.str.extract(rf"(\d+) {k}")[0].astype(float)
    p["run"] = (p.play_type == "run").astype(float)
    p["pid"] = np.where(p.play_type == "run", p.rusher_player_id, p.receiver_player_id)
    ros = read("rosters", y, ["gsis_id", "position"]).dropna().drop_duplicates("gsis_id")
    p = p.dropna(subset=["pid"]).merge(ros, left_on="pid", right_on="gsis_id")
    x = p[p.position.isin(["RB", "FB"])].copy()
    # points the defense had allowed a play, earlier weeks only
    g = x.groupby(["defteam", "week"]).epa.agg(["sum", "size"]).sort_index()
    c = g.groupby(level=0).cumsum() - g
    x = x.join((c["sum"] / (c["size"] + 30)).rename("dprior"), on=["defteam", "week"])
    cols = ["down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "half_seconds_remaining", "posteam_timeouts_remaining", "shotgun", "no_huddle", "nRB", "nTE", "nWR", "defenders_in_box", "run", "dprior", "qb"]
    games = x.game_id.unique()
    fold = x.game_id.map(dict(zip(games, np.random.default_rng(y).permutation(len(games)) % 5, strict=True))).to_numpy()
    X, Y, pred = x[cols].astype(float).to_numpy(), x.epa.to_numpy(), np.zeros(len(x))
    for f in range(5):
        pred[fold == f] = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=100, min_samples_leaf=300, early_stopping=False).fit(X[fold != f], Y[fold != f]).predict(X[fold == f])
    x["left"] = Y - pred
    a = x.groupby("pid").agg(n=("epa", "size"), rate=("epa", "mean"), dml=("left", "mean"))
    a = a[a.n >= 30].assign(season=y, raw=lambda a: a.rate - Y.mean())
    out.append(a.reset_index())
r = pd.concat(out)
first = pd.read_parquet(sys.argv[1])
first = first[first.grp == "back"]
m = r.merge(first[["season", "pid", "raw", "dml", "n"]], on=["season", "pid"], suffixes=("", "_1"))
print(f"backs: {len(r)} player-seasons here, {len(first)} first build, {len(m)} matched; touches equal in {np.mean(m.n == m.n_1):.0%}")
print(f"raw rate correlation between builds {np.corrcoef(m.raw, m.raw_1)[0, 1]:.3f}; DML rating {np.corrcoef(m.dml, m.dml_1)[0, 1]:.3f}; DML against raw here {np.corrcoef(m.raw, m.dml)[0, 1]:.3f}")
# the ceiling: if next season were drawn around the DML rating, how much error it would save over the raw rate
nxt = m[["pid", "season", "n"]].assign(season=m.season - 1).rename(columns={"n": "nn"})
q = m.merge(nxt, on=["pid", "season"]).sort_values("season")
y1 = m[["pid", "season", "raw"]].assign(season=m.season - 1).rename(columns={"raw": "y"})
q = q.merge(y1, on=["pid", "season"])
tr, te = q.season < 2020, q.season >= 2020
F = {}
for col in ("raw", "dml"):
    best = None
    for k in (0, 25, 50, 100, 200, 400, 800):
        A = np.column_stack([np.ones(len(q)), q.n / (q.n + k) * q[col]])
        b = np.linalg.lstsq(A[tr] * np.sqrt(q.nn[tr].to_numpy())[:, None], q.y[tr] * np.sqrt(q.nn[tr]), rcond=None)[0]
        err = np.average((A[tr] @ b - q.y[tr]) ** 2, weights=q.nn[tr])
        if best is None or err < best[0]:
            best = (err, A @ b)
    F[col] = best[1]
d2 = np.average((F["dml"] - F["raw"])[te] ** 2, weights=q.nn[te])
s2 = np.average(q.y[te] ** 2, weights=q.nn[te])
print(f"ceiling (rough, one split: fit before 2020, forecasts from 2020 on): {100 * d2 / (d2 + s2):.1f}% less error")
