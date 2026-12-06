# ruff: noqa: E501
"""I191 (M1-M3): usage momentum for the rest of season: his snap-share change over his last 6 games played (the last 3's mean minus the 3 before),
made before each Saturday, beside rung 2's ROS opportunities (walk, 19 copies) and on the rest boards beside participation.
Run from pcf/:  python -W ignore projects/player-opportunity/build2/i191.py > projects/player-opportunity/build2/i191.txt"""
import json
import polars as pl
from pcf.baselines.crude import yardstick as Y
from pcf.composites.player_opportunity import build as B, frame as F, model as M, ros as R
from pcf.config import get_config

c = pl.col
SEED = get_config().seed
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet").sort("gsis_id", "gw")
picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
pl_ = d.filter(c("played")).select("gsis_id", "gw", "snap_share").sort("gsis_id", "gw").with_columns(
    m3=c("snap_share").rolling_mean(3).over("gsis_id"),
    m3b=c("snap_share").shift(3).rolling_mean(3).over("gsis_id"),
).with_columns(mom=c("m3") - c("m3b")).select("gsis_id", gw_l="gw", mom="mom").drop_nulls().sort("gw_l")
rows = d.select("gsis_id", "game_id", "gw").sort("gw")
mom = rows.join_asof(pl_, left_on="gw", right_on="gw_l", by="gsis_id", strategy="backward", allow_exact_matches=False).select("gsis_id", "game_id", "mom")
d = d.join(mom, on=["gsis_id", "game_id"], how="left").with_columns(mom=c("mom").fill_null(0.0), has_mom=c("mom").is_not_null().cast(pl.Float64))
print(f"momentum known for {100 * d['has_mom'].mean():.1f}% of rows (the rest are 0 with a flag)")
test = list(range(2019, 2025))
rr = c("season").is_in(test) & c("ros_ok")
def run(df, extra, seed=None):
    out = None
    for y in R.SKILL:
        pr = R.prep(picks[y], "_sat")
        def prepare(part, s, y=y, pr=pr):
            p = pr(part, s)
            if seed is not None:
                p = M.shuffle_within(p, ["mom"], ["gw", "pos"], seed)
            return p.with_columns(raw=c(f"raw_{y}"))
        w = M.walk(df, f"ros_{y}", ["raw", "nohist", *extra], test, 2016, prepare=prepare, train_where=c("ros_ok")).select(*B.KEYS, c("pred").alias(f"{y}_pred"))
        out = w if out is None else out.join(w, on=B.KEYS)
    return out.with_columns(opps_pred=c("targets_pred") + c("carries_pred"))
base = run(d, [])
new = run(d, ["mom", "has_mom"])
for col, truth in (("opps_pred", "ros_opps"), ("targets_pred", "ros_targets"), ("carries_pred", "ros_carries")):
    g, lo, hi, per = R.gain_table(new, base, d, rr, col, truth, 0)
    print(f"M1 momentum beside R2, {truth}: {pct(g)} (90% {pct(lo)} to {pct(hi)}) " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items()))
best = max(R.gain_table(run(d, ["mom", "has_mom"], seed=sd), base, d, rr, "opps_pred", "ros_opps", 0)[0] for sd in range(1, 20))
print(f"  copies' best (19): {pct(best)}")
print("\n== the rest boards, beside participation")
played = Y.played_rows()
def walk_all(level, team):
    return pl.concat([R.rung(d, level, picks, [2016], 2014, team=team), R.rung(d, level, picks, list(range(2017, 2025)), 2016, team=team)])
for target in ("receiving", "rushing"):
    board = Y.load_board(target, "rest")
    fr = d.select(*B.KEYS, "mom")
    r = Y.score_input(board, fr, "momentum", beside=("participation",), copies=19, seed=SEED, played=played)
    print(f"  {target}: {pct(r['alone'])} (90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}; range {r['verdict']}")
