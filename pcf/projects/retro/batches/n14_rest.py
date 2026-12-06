# ruff: noqa: E501
"""N14 / I490 and I494: reconciliation with the corrected kappa (the rostered players' rest-of-season share), on every
row and on the regulars only, on the rest-of-season target and on the rest boards. Run from pcf/ -> n14_rest.txt"""
from __future__ import annotations

import json

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.composites.player_opportunity import build as B  # noqa: E402
from pcf.composites.player_opportunity import frame as F  # noqa: E402
from pcf.composites.player_opportunity import model as M  # noqa: E402
from pcf.composites.player_opportunity import ros as R  # noqa: E402
from pcf.config import get_config  # noqa: E402

c = pl.col
SEED = get_config().seed
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
REG = 0.5
# "participation 50%+": the pre-registered reading is the rest-of-season snap SHARE (the spot-check's). Added after that result:
# participation's CHANCE of a snap (the boards' own row rule). Both are run and labelled.
CHANCE = c("p_snap").fill_null(c("p_si")) >= REG
SHARE = c("rest_snap_f") >= REG
TEST = B.TEST
SIDES = ("targets", "carries")
OUT: list[str] = []


def say(s=""):
    print(s, flush=True)
    OUT.append(s)


d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
r2 = pl.concat([R.rung(d, 2, picks, [2016], 2014, team="_sat"), R.rung(d, 2, picks, list(range(2017, 2025)), 2016, team="_sat")])


def kappa(seasons, regulars: bool, rule=SHARE):
    g = d.filter(c("season").is_in(list(seasons)) & c("ros_ok"))
    out = {}
    for y in SIDES:
        t = g.group_by("game_id", "team").agg(
            s=(c(f"ros_{y}").filter(rule).sum() if regulars else c(f"ros_{y}").sum()),
            T=c(f"team_{y}_sat").first(),
        )
        out[y] = float(t["s"].sum() / t["T"].sum())
    return out


def reconciled(mode: str, rule=SHARE) -> pl.DataFrame:
    """all: every row scaled to kappa x T. gap_reg: the whole gap given to the regulars. own_reg: the regulars scaled to their own share."""
    out = []
    j = r2.join(d.select(*B.KEYS, "season", "team", "rest_snap_f", "p_snap", "p_si", "team_targets_sat", "team_carries_sat"), on=B.KEYS)
    for s in range(2016, 2025):
        seasons = range(2014, 2016) if s == 2016 else range(2016, s)
        k, kr = kappa(seasons, False), kappa(seasons, True, rule)
        p = j.filter(c("season") == s)
        reg = rule
        for y in SIDES:
            m, T = c(f"{y}_pred"), c(f"team_{y}_sat")
            tot = m.sum().over("game_id", "team")
            rtot = pl.when(reg).then(m).otherwise(0.0).sum().over("game_id", "team")
            if mode == "all":
                new = m * k[y] * T / pl.when(tot > 0).then(tot).otherwise(1.0)
            elif mode == "gap_reg":
                new = pl.when(reg & (rtot > 0)).then(m + m / rtot * (k[y] * T - tot)).otherwise(m)
            else:
                new = pl.when(reg & (rtot > 0)).then(m * kr[y] * T / rtot).otherwise(m)
            p = p.with_columns(new.clip(lower_bound=0.0).alias(f"{y}_new"))
        out.append(p.select(*B.KEYS, targets_pred="targets_new", carries_pred="carries_new"))
        if s == 2024:
            say(f"  {mode}: kappa before 2024: all {k['targets']:.3f}/{k['carries']:.3f}, regulars {kr['targets']:.3f}/{kr['carries']:.3f} (targets/carries)")
    return pl.concat(out).with_columns(opps_pred=c("targets_pred") + c("carries_pred"))


MODES = {"all rows, corrected kappa (I494)": "all", "regulars take the gap (I490, primary)": "gap_reg", "regulars to their own share (I490, second form)": "own_reg",
         "regulars by chance of a snap take the gap (added)": "gap_reg:chance", "regulars by chance, own share (added)": "own_reg:chance"}
say("== kappa")
P = {name: reconciled(m.split(":")[0], CHANCE if m.endswith("chance") else SHARE) for name, m in MODES.items()}
rows_csv = []
say("\n== ROS opportunities per team game against R2 (gain = share of R2's squared error removed; 90% interval)")
for name, p in P.items():
    for lab, rr in (("2019-2024, all rows", c("season").is_in(TEST) & c("ros_ok")),
                    ("2019-2024, regulars only", c("season").is_in(TEST) & c("ros_ok") & c("pos").is_not_null()),
                    ("2017-2018 (earlier), all rows", c("season").is_in([2017, 2018]) & c("ros_ok"))):
        if lab.endswith("regulars only"):
            keys = d.filter(CHANCE if name.endswith("(added)") or "chance" in name else SHARE).select(B.KEYS)
            g, lo, hi, per = R.gain_table(p.join(keys, on=B.KEYS, how="semi"), r2.join(keys, on=B.KEYS, how="semi"), d, rr, "opps_pred", "ros_opps", 0)
        else:
            g, lo, hi, per = R.gain_table(p, r2, d, rr, "opps_pred", "ros_opps", 0)
        say(f"  {name:48s} {lab:30s}: {pct(g)} ({pct(lo)} to {pct(hi)}) " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items()))
        rows_csv += [{"test": "ros_opps", "input": name, "rows": lab, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g} for s, v in per.items()]

say("\n== The rest boards, beside participation: the reconciled column in place of R2's")
for target, side in (("receiving", "targets"), ("rushing", "carries")):
    board = Y.load_board(target, "rest")
    base = r2.select(*B.KEYS, x_r2=c(f"{side}_pred"))
    for name, p in P.items():
        j = base.join(p.select(*B.KEYS, x_new=c(f"{side}_pred")), on=B.KEYS)
        feats = board.features.join(j, on=board.keys, how="left").with_columns(c(k).fill_null(c(k).median()) for k in ("x_r2", "x_new"))
        f2 = board.forecast(("participation",), extra=["x_r2"], feats=feats)
        fn = board.forecast(("participation",), extra=["x_new"], feats=feats)
        g = Y.gain(fn, f2, board.keys, None)
        per = (fn.select(*board.keys, "season", "y", n="mean").join(f2.select(*board.keys, o="mean"), on=board.keys).drop_nulls()
               .group_by("season").agg(a=((c("n") - c("y")) ** 2).sum(), b=((c("o") - c("y")) ** 2).sum()).sort("season"))
        per = {int(s): 1 - a / b for s, a, b in per.iter_rows()}
        # null: the same adjustment moved among players of the same week
        best = -9.0
        jj = j.join(d.select(*B.KEYS, "gw", "pos"), on=B.KEYS).with_columns(delta=c("x_new") - c("x_r2"))
        for sd in range(1, 20):
            sh = M.shuffle_within(jj, ["delta"], ["gw", "pos"], sd).select(*B.KEYS, x_cp=c("x_r2") + c("delta"))
            fc_ = feats.join(sh, on=board.keys, how="left").with_columns(c("x_cp").fill_null(c("x_cp").median()))
            best = max(best, Y.gain(board.forecast(("participation",), extra=["x_cp"], feats=fc_), f2, board.keys, None).share)
        say(f"  {target:9s} {name:48s}: {pct(g.share)} ({pct(g.lo)} to {pct(g.hi)}); range score {pct(g.range_share)}; copies' best {pct(best)} [" + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items()) + "]")
        rows_csv += [{"test": f"{target}_rest", "input": name, "rows": "board", "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g.share} for s, v in per.items()]
pl.DataFrame(rows_csv).write_csv("projects/retro/batches/n14_rest_seasons.csv")
open("projects/retro/batches/n14_rest.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")
