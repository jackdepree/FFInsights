# ruff: noqa: E501
"""I149 on the yardstick, R3 (reconciled) against R2 directly (S7). Run from pcf/ -> ros3.txt"""
import json
import polars as pl
from pcf.baselines.crude import yardstick as Y
from pcf.composites.player_opportunity import build as B, frame as F, ros as R
c = pl.col
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
def walk_all(level, team):
    return pl.concat([R.rung(d, level, picks, [2016], 2014, team=team), R.rung(d, level, picks, list(range(2017, 2025)), 2016, team=team)])
r2 = walk_all(2, "_sat")
g4 = c("game_id").str.slice(0, 4).cast(pl.Int32)
mint = pl.concat([R.reconcile_walk(d, r2.filter(g4 == 2016), [2016], "_sat", "mint", train_from=2014), R.reconcile_walk(d, r2.filter(g4 >= 2017), list(range(2017, 2025)), "_sat", "mint")])
prop = pl.concat([R.reconcile_walk(d, r2.filter(g4 == 2016), [2016], "_sat", "prop", train_from=2014), R.reconcile_walk(d, r2.filter(g4 >= 2017), list(range(2017, 2025)), "_sat", "prop")])
for target, side in (("receiving", "targets"), ("rushing", "carries")):
    board = Y.load_board(target, "rest")
    fr = lambda df, col, n: df.select(*B.KEYS, c(col).alias(n))  # noqa: E731
    a2 = fr(r2, f"{side}_pred", "x_r2")
    a3 = fr(mint, f"{side}_rec", "x_r3")
    feats = board.features.join(a2, on=board.keys, how="left").join(a3, on=board.keys, how="left").with_columns(c("x_r2").fill_null(c("x_r2").median()), c("x_r3").fill_null(c("x_r3").median()))
    added = ("participation",)
    f2 = board.forecast(added, extra=["x_r2"], feats=feats)
    f3 = board.forecast(added, extra=["x_r3"], feats=feats)
    g = Y.gain(f3, f2, board.keys, None)
    print(f"{target}: R3 (MinT) in place of R2, beside participation: {pct(g.share)} (90% {pct(g.lo)} to {pct(g.hi)}); range score {pct(g.range_share)}")
    a4 = fr(prop, f"{side}_rec", "x_r4")
    feats = feats.join(a4, on=board.keys, how="left").with_columns(c("x_r4").fill_null(c("x_r4").median()))
    f4 = board.forecast(added, extra=["x_r4"], feats=feats)
    g = Y.gain(f3, f4, board.keys, None)
    print(f"{target}: MinT against proportional: {pct(g.share)} (90% {pct(g.lo)} to {pct(g.hi)})")
