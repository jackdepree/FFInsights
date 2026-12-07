"""N17, the CEO's H74: plays matched by the other experts' outputs. Odds and pass rules: N17_bets.md.

For each dropback or run of 2019-2024, its 300 nearest plays from earlier seasons (2017 on), in a
space of other experts' outputs: context-live's own expectations of the play (the back-history's
calls edition, run b68c042b), last season's VOE job values and plus-minus of the players on the
field, team-efficiency's pre-game ratings, schemes-v2's pre-game trait forecasts, and the situation.
Their mean leftover from context-live is added to context-live's expectation. The alternative: a
straight linear fit of the same leftover on the same columns, from the same earlier plays.

The bets file says "success and yards"; the back-history carries completion, sack, air yards and
rushing yards, so those four are the outcomes (champion success and yards rates start in 2023,
leaving no earlier plays to match).

A first run matched sacks on every dropback column and "gained" 16%: those columns are blank on
sacks, which gives the outcome away. The sack match now uses only columns every dropback has.

Run from pcf/: <venv python> projects/retro/batches/n17_h74.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
import time
import warnings
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.neighbors import NearestNeighbors

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n17_common import LAST, Out, data_dir, read_to_last  # noqa: E402

from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import ladder as L  # noqa: E402
from pcf.validation.compare import compare  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
TEST = tuple(range(2019, 2025))
KS = (300, 100, 1000)  # 300 is the verdict (context-live's own neighbour count)
out = Out("n17_h74")
t0 = time.time()
OUT_DIR = data_dir() / "outputs"
gid_season = c("game_id").str.slice(0, 4).cast(pl.Int32)

d = D.load()
p = read_to_last(D.cache_dir() / "outcomes.parquet")
inp = L.Inputs(p, d["on_field"])

# ---------------------------------------------------------------- context-live's expectations
ctx = (pl.scan_parquet(OUT_DIR / "context-live" / "b68c042b087948f8b25fbb6a7903105d" / "back_calls16.parquet")
       .filter(c("season") <= LAST).select("game_id", "play_id", "quantity", "mean").collect()
       .pivot(on="quantity", index=["game_id", "play_id"], values="mean"))  # fmt: skip

# ---------------------------------------------------------------- the players on the field, last season's values
vals = dict(L.ship_vals(inp))
vals["pm"] = inp.pm.select("gsis_id", "season", v="pm")
onv = inp.on.select("game_id", "play_id", "gsis_id", "season", "side")
for name, v in vals.items():
    onv = onv.join(v.select("gsis_id", season=c("season") + 1, **{name: c("v")}).with_columns(c("season").cast(pl.Int32)),
                   on=["gsis_id", "season"], how="left")  # fmt: skip
onv = onv.with_columns(c(list(vals)).fill_null(0.0))
off = onv.filter(c("side") == "offense").group_by("game_id", "play_id").agg(
    v_qb=c("qb").sum(), v_back=c("back").sum(), v_recv=c("receiver").sum(), v_pm_off=c("pm").sum())
de = onv.filter(c("side") == "defense").group_by("game_id", "play_id").agg(
    v_rush=c("rush").sum(), v_cover=c("cover").sum(), v_rund=c("run_d").sum(), v_pm_def=c("pm").sum())

# ---------------------------------------------------------------- pre-game team columns
te = (pl.scan_parquet(OUT_DIR / "team-efficiency" / "off_next3_change" / "0d6fc9fb783b4198aafb17dc3f730bf1" / "history.parquet")
      .filter(gid_season <= LAST).select("game_id", "team", "off_rating", "def_rating").collect()
      .unique(["game_id", "team"]))  # fmt: skip
SCHEMES = {"pass_oe_rung2": "113ae2db33d9420e94bff28115903c70", "shotgun_rung2": "dfa8be869d8141c2804a0fd1bd8bdc30",
           "depth_rung2": "b3fb56d819f942b5a78148aa42864347", "tempo_shrunk": "88ffef17f0334deeb8612daf9c3fa093"}  # fmt: skip
x = p.select("game_id", "play_id", "season", "week", "posteam", "defteam", "pass", "down", "ydstogo", "yardline_100",
             "score_differential", "yards_gained", "complete_pass", "sack", "air_yards")  # fmt: skip
x = x.join(ctx, on=["game_id", "play_id"], how="inner").join(off, on=["game_id", "play_id"], how="left").join(de, on=["game_id", "play_id"], how="left")
x = x.join(te.select("game_id", posteam="team", off_rating="off_rating"), on=["game_id", "posteam"], how="left")
x = x.join(te.select("game_id", defteam="team", def_rating="def_rating"), on=["game_id", "defteam"], how="left")
for name, run in SCHEMES.items():
    h = (pl.scan_parquet(OUT_DIR / "schemes-v2" / name / run / "history.parquet").filter(gid_season <= LAST)
         .select("game_id", posteam="team", **{name: c("mean")}).collect().unique(["game_id", "posteam"]))  # fmt: skip
    x = x.join(h, on=["game_id", "posteam"], how="left")
x = x.sort("season", "week", "game_id", "play_id")
out(f"{x.height:,} plays with context-live's expectation, {x['season'].min()}-{x['season'].max()} ({time.time() - t0:.0f}s)")

TEAM = ["off_rating", "def_rating", *SCHEMES]
SIT = ["down", "ydstogo", "yardline_100", "score_differential"]
SETS = {
    "dropback": ["completion_prob", "sack_prob", "pressure_prob", "air_yards_exp", "time_to_throw_exp",
                 "v_qb", "v_recv", "v_rush", "v_cover", "v_pm_off", "v_pm_def", *TEAM, *SIT],
    # sacks: context-live's completion, air-yards, time-to-throw and pressure numbers are blank on a
    # sack (a blank gives the answer away), so only columns every dropback has
    "sack": ["sack_prob", "v_qb", "v_recv", "v_rush", "v_cover", "v_pm_off", "v_pm_def", *TEAM, *SIT],
    "run": ["rush_yards_exp", "v_back", "v_rund", "v_pm_off", "v_pm_def", *TEAM, *SIT],
}  # fmt: skip
OUTCOMES = {  # name: (set, actual, expectation, rows)
    "rush yards": ("run", "yards_gained", "rush_yards_exp", c("pass") == 0),
    "completion": ("dropback", "complete_pass", "completion_prob", (c("pass") == 1) & (c("sack") == 0)),
    "sack": ("sack", "sack", "sack_prob", c("pass") == 1),
    "air yards": ("dropback", "air_yards", "air_yards_exp", (c("pass") == 1) & (c("sack") == 0)),
}
result = {}
for name, (kind, y, e, rows) in OUTCOMES.items():
    f = x.filter(rows & c(e).is_not_null())
    X = f.select(SETS[kind]).to_numpy().astype(float)
    season = f["season"].to_numpy()
    exp = f[e].to_numpy().astype(float)
    act = f[y].fill_null(0).to_numpy().astype(float)
    left = act - exp
    knn = {k: np.full(f.height, np.nan) for k in KS}
    lin = np.full(f.height, np.nan)
    for t in TEST:
        tr, test = season < t, season == t
        mu = np.nanmean(X[tr], 0)
        sd = np.nanstd(X[tr], 0) + 1e-12
        A = np.nan_to_num((X[tr] - mu) / sd)
        B = np.nan_to_num((X[test] - mu) / sd)
        nn = NearestNeighbors(n_neighbors=max(KS), algorithm="brute", n_jobs=4).fit(A)
        idx = nn.kneighbors(B, return_distance=False)
        for k in KS:
            knn[k][test] = left[tr][idx[:, :k]].mean(1)
        A1 = np.column_stack([np.ones(len(A)), A])
        beta = np.linalg.lstsq(A1, left[tr], rcond=None)[0]
        lin[test] = np.column_stack([np.ones(len(B)), B]) @ beta
    m = np.isin(season, TEST)
    keys = f.filter(pl.Series(m)).select("game_id", "play_id", step=c("season") * 100 + c("week"), season="season")

    def scored(add, keys=keys, act=act, exp=exp, m=m):
        return keys.with_columns(loss=pl.Series((act[m] - exp[m] - add[m]) ** 2))

    base = scored(np.zeros(f.height))
    bl = base["loss"].mean()

    def gain(new, ref, bl=bl):
        r = compare(new, ref, ["game_id", "play_id"], block="step")
        return -100 * r.diff / bl, -100 * r.hi / bl, -100 * r.lo / bl

    out(f"\n== {name}: {keys.height:,} plays")
    line = scored(lin)
    for k in KS:
        s = scored(knn[k])
        g, lo, hi = gain(s, base)
        g2, lo2, hi2 = gain(s, line)
        out(f"  {k} nearest, added to context-live: {g:+.3f}% (90% {lo:+.3f} to {hi:+.3f}); against the linear fit {g2:+.3f}% ({lo2:+.3f} to {hi2:+.3f})")
        if k == 300:
            result[name] = (lo > 0, lo2 > 0)
            j = s.join(base.select("game_id", "play_id", b="loss"), on=["game_id", "play_id"])
            by = j.group_by("season").agg(g=100 * (1 - c("loss").sum() / c("b").sum())).sort("season")
            by = dict(zip(by["season"].to_list(), by["g"].to_list(), strict=True))
            out("      by season: " + ", ".join(f"{s_} {v:+.3f}" for s_, v in by.items()))
            out.season(f"H74 300 nearest|{name}", by)
    g, lo, hi = gain(line, base)
    out(f"  the linear fit on the same columns, added: {g:+.3f}% ({lo:+.3f} to {hi:+.3f}) ({time.time() - t0:.0f}s)")

n_real = sum(v[0] for v in result.values())
n_pay = sum(v[0] and v[1] for v in result.values())
out(f"\nVERDICT H74 real: {n_real} of 4 outcomes have matched plays' leftover predicting the play's (interval above 0)")
out(f"VERDICT H74 pays (also beats the linear fit): {n_pay} of 4")
out.save()
