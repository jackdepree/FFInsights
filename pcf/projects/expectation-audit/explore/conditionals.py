# ruff: noqa: E501, E731
"""expectation-audit, H261 on free in-play events (2026-12-15; no Big Data Bowl download, the CEO).

Each outcome twice, on context-live's plays (2022-2024; test 2023 trained on 2022, 2024 trained on 2022-2023):
  before   the situation and the calls (context-live's 'live' fields), as the expectation before the snap
  given    the same plus one event within the play that free data records
Events: the run's direction (play-by-play run_location and run_gap); the QB out of the pocket (FTN); a contested
ball (FTN); the pressure (participation; known after the season, test 2024 only); the catch point (air yards
and pass location, for yards after the catch).
The score: held-out share of the squared error removed against the training mean (R-squared; for a chance, the
share of the Brier score removed). Fitting noise: a second seed of the 'given' model.

Pass rule, written before this ran: H261 (as worded) holds if at least one outcome under 0.20 before the snap
reaches 0.20 or more given a free event, beyond the seed noise. Claude's odds (HUNCHES.md H261): 55% for
rush yards given contact, which free data can't see; the stand-in has no odds of its own.
Run from pcf/:  uv run python -u projects/expectation-audit/explore/conditionals.py > projects/expectation-audit/explore/conditionals.txt
"""

from pcf.core.seal import seal

seal()

import glob

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

from pcf.experts.context_live import plays, run

c = pl.col
T = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/tables/"
S = [2022, 2023, 2024]


def part(name, cols):
    fs = [f for s in S for f in glob.glob(T + f"{name}/season={s}/*.parquet")]
    return pl.concat([pl.scan_parquet(f).select(cols).collect() for f in fs], how="diagonal_relaxed").with_columns(c("play_id").cast(pl.Float64))


base = run.load(S).with_columns(c("play_id").cast(pl.Float64))
pbp = part("play/pbp", ["game_id", "play_id", "run_location", "run_gap", "pass_location", "yards_after_catch", "complete_pass"])
ftn = part("play/ftn", ["game_id", "play_id", "is_qb_out_of_pocket", "is_contested_ball"])
d = base.join(pbp, on=["game_id", "play_id"], how="left").join(ftn, on=["game_id", "play_id"], how="left")
d = d.with_columns(
    dir_l=(c("run_location") == "left").cast(pl.Float64), dir_r=(c("run_location") == "right").cast(pl.Float64),
    gap_end=(c("run_gap") == "end").cast(pl.Float64), gap_tackle=(c("run_gap") == "tackle").cast(pl.Float64), gap_guard=(c("run_gap") == "guard").cast(pl.Float64),
    oop=c("is_qb_out_of_pocket").cast(pl.Float64), contested=c("is_contested_ball").cast(pl.Float64),
    loc_mid=(c("pass_location") == "middle").cast(pl.Float64), pressure=c("pressure_y").cast(pl.Float64),
    yac=c("yards_after_catch").cast(pl.Float64))
LIVE = [x for x in plays.FIELD_SETS["live"] if x not in plays.CATEGORICAL]
DIR = ["dir_l", "dir_r", "gap_end", "gap_tackle", "gap_guard"]
CASES = [
    # (outcome label, target column, population filter, event fields, test seasons)
    ("rush yards", "yards", c("is_run"), DIR, [2023, 2024]),
    ("run success", "success_y", c("is_run"), DIR, [2023, 2024]),
    ("dropback yards", "yards", c("is_dropback"), ["oop"], [2023, 2024]),
    ("dropback yards", "yards", c("is_dropback"), ["pressure"], [2024]),
    ("dropback yards", "yards", c("is_dropback"), ["pressure", "oop"], [2024]),
    ("sack", "sack_y", c("is_dropback"), ["pressure"], [2024]),
    ("sack", "sack_y", c("is_dropback"), ["pressure", "oop"], [2024]),
    ("completion", "complete_y", c("is_attempt"), ["oop"], [2023, 2024]),
    ("completion", "complete_y", c("is_attempt"), ["contested"], [2023, 2024]),
    ("completion", "complete_y", c("is_attempt"), ["pressure", "oop", "contested"], [2024]),
    ("depth of target", "air_yards_y", c("is_attempt"), ["oop"], [2023, 2024]),
    ("depth of target", "air_yards_y", c("is_attempt"), ["pressure", "oop"], [2024]),
    ("yards after the catch", "yac", c("is_attempt") & (c("complete_pass") == 1), ["air_yards_y", "loc_mid"], [2023, 2024]),
    ("yards after the catch", "yac", c("is_attempt") & (c("complete_pass") == 1), ["air_yards_y", "loc_mid", "contested", "oop"], [2023, 2024]),
]


def r2(y, p, ytrain):
    return float(1 - np.mean((y - p) ** 2) / np.mean((y - ytrain.mean()) ** 2))


def fit_pred(tr, te, x, y, seed):
    m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.06, random_state=seed).fit(tr.select(x).to_numpy().astype(float), tr[y].to_numpy().astype(float))
    return m.predict(te.select(x).to_numpy().astype(float))


rows = []
for label, y, pop, ev, tests in CASES:
    sub = d.filter(pop & c(y).is_not_null()).drop_nulls(ev)
    ys, pb, pg, pg2, yt = [], [], [], [], []
    for s in tests:
        tr = sub.filter((c("season") < s) & (c("season") >= (2023 if "pressure" in ev else 2022)))
        te = sub.filter(c("season") == s)
        ys.append(te[y].to_numpy().astype(float)); yt.append(np.full(te.height, tr[y].mean()))
        pb.append(fit_pred(tr, te, LIVE, y, 0)); pg.append(fit_pred(tr, te, LIVE + ev, y, 0)); pg2.append(fit_pred(tr, te, LIVE + ev, y, 1))
    Y, B, G, G2, M = map(np.concatenate, (ys, pb, pg, pg2, yt))
    sst = np.mean((Y - M) ** 2)
    r = dict(outcome=label, event="+".join(ev), seasons=str(tests), n=len(Y), r2_before=1 - np.mean((Y - B) ** 2) / sst,
             r2_given=1 - np.mean((Y - G) ** 2) / sst, seed_noise=abs(np.mean((Y - G) ** 2) - np.mean((Y - G2) ** 2)) / sst)
    r["in_band"] = r["r2_before"] < 0.2 <= r["r2_given"]
    rows.append(r)
    print(r, flush=True)
with pl.Config(tbl_rows=30, tbl_cols=10, float_precision=3, tbl_width_chars=250):
    print(pl.DataFrame(rows))
