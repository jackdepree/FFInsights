# ruff: noqa: E501
"""Round 2, rest of season, part 2: ranges (S9), the earlier seasons (S10), I412 (S8), the yardstick (S3, S4, S7).
Run from pcf/:  python projects/player-opportunity/build2/ros2.py > projects/player-opportunity/build2/ros2.txt"""
import json
import numpy as np
import polars as pl
from pcf.baselines.crude import yardstick as Y
from pcf.composites.player_opportunity import build as B, frame as F, model as M, ros as R
from pcf.config import get_config

c = pl.col
TEST = B.TEST
SEED = get_config().seed
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
BOARD_SEASONS = list(range(2016, 2025))


def board_seasons(board, frame, beside=()):
    cols = [k for k in frame.columns if k not in board.keys]
    feats = board.features.join(frame, on=board.keys, how="left").with_columns(c(k).fill_null(c(k).median()) for k in cols)
    added = tuple(sorted(beside))
    crude = board.forecast(added).select(*board.keys, "season", "y", base="mean")
    new = board.forecast(added, extra=cols, feats=feats).select(*board.keys, "mean")
    x = crude.join(new, on=board.keys, how="inner").drop_nulls(["y", "mean", "base"])
    agg = x.group_by("season").agg(a=((c("mean") - c("y")) ** 2).sum(), b=((c("base") - c("y")) ** 2).sum()).sort("season")
    return {int(s): float(1 - a / b) for s, a, b in agg.iter_rows()}


def walk_all(d, level, picks, team):
    a = R.rung(d, level, picks, list(range(2017, 2025)), 2016, team=team)
    b = R.rung(d, level, picks, [2016], 2014, team=team)
    return pl.concat([b, a])


def main():
    d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
    pg, tg = F.player_games()
    t = F.team_games(tg)
    picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
    rows = c("season").is_in(TEST) & c("ros_ok")
    r0, r1, r2 = (pl.read_parquet(F.cache_dir() / f"ros_{k}.parquet") for k in ("r0", "r1", "r2"))
    # variance weights fitted (I149): print a, b for the last test season
    tr = r2.join(d.select(*B.KEYS, "season", "ros_ok", "ros_targets", "ros_carries"), on=B.KEYS).filter((c("season") < 2024) & c("ros_ok"))
    for y in ("targets", "carries"):
        print(f"I149 variance weights (a, b), {y}, seasons before 2024: {R.var_params(tr[f'ros_{y}'].to_numpy(), tr[f'{y}_pred'].to_numpy())}")
    wa = {"r0": walk_all(d, 0, picks, "_r"), "r1": walk_all(d, 1, picks, "_r"), "r2": walk_all(d, 2, picks, "_sat")}
    # ---------------- ranges (S9)
    print("\n== ROS ranges (80%), test seasons, per position, by rung")
    for name, p in wa.items():
        rg = R.range_walk(d, p, "opps_pred", "ros_opps", TEST)
        rg = rg.join(d.select(*B.KEYS, "ros_ok"), on=B.KEYS).filter(c("ros_ok"))
        line = []
        for pos in ("RB", "WR", "TE"):
            x = rg.filter(c("pos") == pos)
            cov = float(((x["ros_opps"] >= x["q10"]) & (x["ros_opps"] <= x["q90"])).mean())
            rs = float(M.pinball(x.select("q10", "q50", "q90").to_numpy(), x["ros_opps"].to_numpy()).mean())
            line.append(f"{pos} cover {100*cov:.1f}% range score {rs:.4f}")
        print(f"  {name}: " + "; ".join(line))
    # ---------------- earlier seasons (S10): 2014-2015 stand-in form (no participation forecast before 2016), train from 2013
    print("\n== Earlier seasons 2014-2015 (W14), stand-in form (his own rest forecast = last-8 snap share x games played)")
    d2 = d.with_columns(rest_snap_f=c("snap_r8") * c("p_si"))
    E = [2014, 2015]
    e0 = R.rung(d2, 0, picks, E, 2013)
    e1 = R.rung(d2, 1, picks, E, 2013)
    e2 = R.rung(d2, 2, picks, E, 2013, team="_sat")
    er = c("season").is_in(E) & c("ros_ok")
    for a, b, lab in ((e1, e0, "r1 vs r0"), (e2, e1, "r2 vs r1")):
        g, lo, hi, per = R.gain_table(a, b, d2, er, "opps_pred", "ros_opps", 0)
        print(f"  {lab}: {pct(g)} (90% {pct(lo)} to {pct(hi)}) " + " ".join(f"{s}:{100*v:+.2f}" for s, v in per.items()))
    E2 = [2017, 2018]
    er2 = c("season").is_in(E2) & c("ros_ok")
    print("  2017-2018 (participation's rest forecast exists; the walk forecasts these seasons before the test window):")
    for a, b, lab in ((wa["r1"], wa["r0"], "r1 vs r0"), (wa["r2"], wa["r1"], "r2 vs r1")):
        g, lo, hi, per = R.gain_table(a, b, d, er2, "opps_pred", "ros_opps", 0)
        print(f"  {lab}: {pct(g)} (90% {pct(lo)} to {pct(hi)}) " + " ".join(f"{s}:{100*v:+.2f}" for s, v in per.items()))
    # ---------------- I412 (S8)
    print("\n== I412: the bye and the rest-of-season share")
    bf = R.bye_flags(t)
    dd = d.join(bf, on=["game_id", "team"], how="left").with_columns(c("bye_past", "bye_ahead").fill_null(0.0))
    dd = dd.with_columns(rank=c("rest_snap_f").rank("ordinal", descending=True).over("game_id", "team", "pos"))
    dd = dd.with_columns(backup=(c("rank") > c("pos").replace_strict({"RB": 1, "WR": 3, "TE": 1}, return_dtype=pl.Int64)).cast(pl.Float64))
    # rows at the last game before the bye: forecast vs the player's realised mean snap share in games after it
    pre = dd.filter((c("bye_ahead") == 1.0)).sort("gw").group_by("gsis_id", "season").agg(c("*").last())  # the last pre-bye row of each player-season
    post = dd.filter(c("bye_past") == 1.0).group_by("gsis_id", "season").agg(post_share=c("snap_share").mean(), post_n=pl.len())
    x = pre.join(post, on=["gsis_id", "season"]).filter(c("season").is_between(2016, 2024) & (c("post_n") >= 3) & c("rest_snap").is_not_null())
    x = x.with_columns(over=c("rest_snap") - c("post_share"))
    for lab, flt in (("backups", c("backup") == 1.0), ("starters", c("backup") == 0.0)):
        y = x.filter(flt)
        v = y["over"].to_numpy()
        boot = [np.mean(np.random.default_rng(i).choice(v, len(v))) for i in range(1000)]
        print(f"  {lab}: n {len(v)}, forecast minus realised post-bye share {100*v.mean():+.2f} points of share (90% {100*np.quantile(boot,.05):+.2f} to {100*np.quantile(boot,.95):+.2f})")
    # the step in the ROS forecast
    dd = dd.with_columns(bye_past_backup=c("bye_past") * c("backup"), bye_ahead_backup=c("bye_ahead") * c("backup"))
    base = B.prep_pull(picks["targets"])
    out = None
    for y in ("targets", "carries"):
        pr = R.prep(picks[y], "_sat")
        def prepare(part, s, y=y, pr=pr):
            return pr(part, s).with_columns(raw=c(f"raw_{y}"))
        w = M.walk(dd, f"ros_{y}", ["raw", "nohist", "bye_past_backup", "bye_ahead_backup"], TEST, 2016, prepare=prepare, train_where=c("ros_ok"))
        w = w.select(*B.KEYS, c("pred").alias(f"{y}_pred"))
        out = w if out is None else out.join(w, on=B.KEYS)
    out = out.with_columns(opps_pred=c("targets_pred") + c("carries_pred"))
    g, lo, hi, per = R.gain_table(out, r2, dd, rows, "opps_pred", "ros_opps", 0)
    print(f"  the bye step beside r2: {pct(g)} (90% {pct(lo)} to {pct(hi)}) " + " ".join(f"{s%100:02d}:{100*v:+.2f}" for s, v in per.items()))
    best = -9
    for sd in range(1, 20):
        cp = dd.with_columns(c(k) for k in ())
        sh = M.shuffle_within(dd, ["bye_past_backup", "bye_ahead_backup"], ["gw", "pos"], sd)
        o = None
        for y in ("targets", "carries"):
            pr = R.prep(picks[y], "_sat")
            def prepare(part, s, y=y, pr=pr):
                return pr(part, s).with_columns(raw=c(f"raw_{y}"))
            w = M.walk(sh, f"ros_{y}", ["raw", "nohist", "bye_past_backup", "bye_ahead_backup"], TEST, 2016, prepare=prepare, train_where=c("ros_ok")).select(*B.KEYS, c("pred").alias(f"{y}_pred"))
            o = w if o is None else o.join(w, on=B.KEYS)
        o = o.with_columns(opps_pred=c("targets_pred") + c("carries_pred"))
        best = max(best, R.gain_table(o, r2, dd, rows, "opps_pred", "ros_opps", 0)[0])
    print(f"  copies' best (19): {pct(best)}")
    # ---------------- the yardstick (S3, S4, S7)
    print("\n== The yardstick, rest of season (receiving_rest, rushing_rest), beside participation, 19 copies")
    played = Y.played_rows()
    rec = R.reconcile_walk(d, r2, TEST, "_sat", "mint")
    # reconcile every board season too: use 2017-2024 walk preds
    g4 = c("game_id").str.slice(0, 4).cast(pl.Int32)
    rec_all = pl.concat([
        R.reconcile_walk(d, wa["r2"].filter(g4 == 2016), [2016], "_sat", "mint", train_from=2014),
        R.reconcile_walk(d, wa["r2"].filter(g4 >= 2017), list(range(2017, 2025)), "_sat", "mint"),
    ])
    rows_out = []
    for target, side in (("receiving", "targets"), ("rushing", "carries")):
        board = Y.load_board(target, "rest")
        frames = {
            f"R1 ROS {side}": wa["r1"].select(*B.KEYS, c(f"{side}_pred").alias(f"po_r1_ros_{side}")),
            f"R2 ROS {side}": wa["r2"].select(*B.KEYS, c(f"{side}_pred").alias(f"po_r2_ros_{side}")),
            f"R3 reconciled ROS {side} (I149)": rec_all.select(*B.KEYS, c(f"{side}_rec").alias(f"po_r3_ros_{side}")),
        }
        for name, fr in frames.items():
            r = Y.score_input(board, fr, name, beside=("participation",), copies=19, seed=SEED, played=played)
            per = board_seasons(board, fr, ("participation",))
            print(f"  {target:9s} {name:34s}: {pct(r['alone'])} (90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}; range {r['verdict']} [{' '.join(f'{s%100:02d}:{100*v:+.2f}' for s, v in per.items())}]", flush=True)
            for s, v in per.items():
                rows_out.append({"board": target, "input": name, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * r["alone"], "copies_max_pct": 100 * r["copies_max"], "counts": r["counts"]})
    pl.DataFrame(rows_out).write_csv("projects/player-opportunity/build2/ros_yardstick_seasons.csv")


main()
