# ruff: noqa: E501
"""The CEO's control (C1-C4): counts + participation's rest snap share, against R1 and R2, ROS; boards; earlier seasons.
Run from pcf/:  python -W ignore projects/player-opportunity/build2/control.py > projects/player-opportunity/build2/control.txt"""
import json
import polars as pl
from pcf.baselines.crude import yardstick as Y
from pcf.composites.player_opportunity import build as B, frame as F, model as M, ros as R
from pcf.config import get_config

c = pl.col
SEED = get_config().seed
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
d = d.with_columns(
    cnt_t=c("targets_r8") * c("r0_frac"), cnt_c=c("carries_r8") * c("r0_frac"),
    ratio_t=c("targets_r8") * c("rest_snap_f") / c("snap_r8").clip(0.05), ratio_c=c("carries_r8") * c("rest_snap_f") / c("snap_r8").clip(0.05),
)
def ctrl(df, test, train_from):
    out = None
    for y, k in (("targets", "t"), ("carries", "c")):
        w = M.walk(df, f"ros_{y}", [f"cnt_{k}", "rest_snap_f", f"ratio_{k}", "nohist"], test, train_from, train_where=c("ros_ok")).select(*B.KEYS, c("pred").alias(f"{y}_pred"))
        out = w if out is None else out.join(w, on=B.KEYS)
    return out.with_columns(opps_pred=c("targets_pred") + c("carries_pred"))
test = list(range(2019, 2025))
rr = c("season").is_in(test) & c("ros_ok")
P = {k: pl.read_parquet(F.cache_dir() / f"ros_{k}.parquet") for k in ("r0", "r1", "r2")}
C = ctrl(d, test, 2016)
def show(a, b, lab, rows=rr, dd=d):
    for col, truth in (("opps_pred", "ros_opps"), ("targets_pred", "ros_targets"), ("carries_pred", "ros_carries")):
        g, lo, hi, per = R.gain_table(a, b, dd, rows, col, truth, 0)
        print(f"{lab}, {truth}: {pct(g)} (90% {pct(lo)} to {pct(hi)}) " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items()), flush=True)
    return R.gain_table(a, b, dd, rows, "opps_pred", "ros_opps", 0)[0]
print("== ROS opportunities per team game, 2019-2024")
gc0 = show(C, P["r0"], "C against R0")
g10 = show(P["r1"], P["r0"], "R1 against R0")
gr1 = show(P["r1"], C, "R1 against C")
gr2 = show(P["r2"], C, "R2 against C")
show(P["r2"], P["r1"], "R2 against R1")
print(f"C's share of R1's gain over R0: {gc0 / g10:.3f}; R1's edge over C {pct(gr1)}; R2's edge over C {pct(gr2)}")
for pos in ("RB", "WR", "TE"):
    a = R.gain_table(P["r1"], C, d, rr & (c("pos") == pos), "opps_pred", "ros_opps", 0)[:3]
    b = R.gain_table(P["r2"], C, d, rr & (c("pos") == pos), "opps_pred", "ros_opps", 0)[:3]
    print(f"  {pos}: R1 over C {pct(a[0])} ({pct(a[1])},{pct(a[2])}); R2 over C {pct(b[0])} ({pct(b[1])},{pct(b[2])})")
print("\n== earlier seasons 2017-2018 (participation exists; trained on 2016-17)")
E2 = [2017, 2018]
Ce = ctrl(d, E2, 2016)
r1e = R.rung(d, 1, picks, E2, 2016); r2e = R.rung(d, 2, picks, E2, 2016, team="_sat"); r0e = R.rung(d, 0, picks, E2, 2016)
er = c("season").is_in(E2) & c("ros_ok")
show(Ce, r0e, "C against R0", er); show(r1e, Ce, "R1 against C", er); show(r2e, Ce, "R2 against C", er)
print("\n== earlier seasons 2014-2015, stand-in rest forecast (trained from 2013)")
d2 = d.with_columns(rest_snap_f=c("snap_r8") * c("p_si"))
d2 = d2.with_columns(ratio_t=c("targets_r8") * c("rest_snap_f") / c("snap_r8").clip(0.05), ratio_c=c("carries_r8") * c("rest_snap_f") / c("snap_r8").clip(0.05))
E1 = [2014, 2015]; e1r = c("season").is_in(E1) & c("ros_ok")
Cs = ctrl(d2, E1, 2013)
show(Cs, R.rung(d2, 0, picks, E1, 2013), "C (stand-in) against R0", e1r, d2)
show(R.rung(d2, 1, picks, E1, 2013), Cs, "R1 (stand-in) against C", e1r, d2)
print("\n== the rest boards, beside participation (2016 trained on 2014-2015 stand-ins as for R1/R2)")
played = Y.played_rows()
def walk_all(level, team):
    return pl.concat([R.rung(d, level, picks, [2016], 2014, team=team), R.rung(d, level, picks, list(range(2017, 2025)), 2016, team=team)])
Call = pl.concat([ctrl(d.with_columns(rest_snap_f=c("snap_r8") * c("p_si")).with_columns(ratio_t=c("targets_r8") * c("rest_snap_f") / c("snap_r8").clip(0.05), ratio_c=c("carries_r8") * c("rest_snap_f") / c("snap_r8").clip(0.05)), [2016], 2014), ctrl(d, list(range(2017, 2025)), 2016)])
R2all = walk_all(2, "_sat"); R1all = walk_all(1, "_r")
for target, side in (("receiving", "targets"), ("rushing", "carries")):
    board = Y.load_board(target, "rest")
    fc = Call.select(*B.KEYS, c(f"{side}_pred").alias("po_ctrl")); f1 = R1all.select(*B.KEYS, c(f"{side}_pred").alias("po_r1")); f2 = R2all.select(*B.KEYS, c(f"{side}_pred").alias("po_r2"))
    for name, fr in (("C", fc), ("R1", f1), ("R2", f2)):
        r = Y.score_input(board, fr, name, beside=("participation",), copies=19, seed=SEED, played=played)
        print(f"  {target:9s} {name:3s} beside participation: {pct(r['alone'])} (90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}", flush=True)
    feats = board.features.join(fc, on=board.keys, how="left").join(f2, on=board.keys, how="left").with_columns(c(k).fill_null(c(k).median()) for k in ("po_ctrl", "po_r2"))
    a = board.forecast(("participation",), extra=["po_ctrl", "po_r2"], feats=feats); b = board.forecast(("participation",), extra=["po_ctrl"], feats=feats)
    g = Y.gain(a, b, board.keys, None)
    print(f"  {target:9s} R2 beside participation and C: {pct(g.share)} (90% {pct(g.lo)} to {pct(g.hi)})")
    per = a.select(*board.keys, "season", "y", n="mean").join(b.select(*board.keys, o="mean"), on=board.keys).drop_nulls().group_by("season").agg(e1=((c("n") - c("y")) ** 2).sum(), e0=((c("o") - c("y")) ** 2).sum()).sort("season")
    print("    per season: " + " ".join(f"{s % 100:02d}:{100 * (1 - e1 / e0):+.2f}" for s, e1, e0 in per.iter_rows()))
