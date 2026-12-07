# ruff: noqa: E501
"""N15 / I530: why do the rest boards like the reconciliation (all rows, corrected kappa) when its own target ties?
R2 against the reconciled column on the outcome as opportunities, one change at a time; then the boards split by rows.
Run from pcf/ -> n15_i530.txt"""
from __future__ import annotations

import json

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.composites.player_opportunity import build as B  # noqa: E402
from pcf.composites.player_opportunity import frame as F  # noqa: E402
from pcf.composites.player_opportunity import ros as R  # noqa: E402

c = pl.col
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
OUT: list[str] = []
CSV: list[dict] = []
SIDES = ("targets", "carries")


def say(s=""):
    print(s, flush=True)
    OUT.append(s)


d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
r2 = pl.concat([R.rung(d, 2, picks, [2016], 2014, team="_sat"), R.rung(d, 2, picks, list(range(2017, 2025)), 2016, team="_sat")])

# N14's reconciled column: every row scaled to kappa x the team's forecast
j = r2.join(d.select(*B.KEYS, "season", "team", "team_targets_sat", "team_carries_sat"), on=B.KEYS)
parts = []
for s in range(2016, 2025):
    g = d.filter(c("season").is_in(list(range(2014, 2016) if s == 2016 else range(2016, s))) & c("ros_ok"))
    p = j.filter(c("season") == s)
    for y in SIDES:
        t = g.group_by("game_id", "team").agg(s=c(f"ros_{y}").sum(), T=c(f"team_{y}_sat").first())
        k = float(t["s"].sum() / t["T"].sum())
        tot = c(f"{y}_pred").sum().over("game_id", "team")
        p = p.with_columns((c(f"{y}_pred") * k * c(f"team_{y}_sat") / pl.when(tot > 0).then(tot).otherwise(1.0)).alias(f"{y}_new"))
    parts.append(p.select(*B.KEYS, targets_pred="targets_new", carries_pred="carries_new"))
rec = pl.concat(parts).with_columns(opps_pred=c("targets_pred") + c("carries_pred"))

# per game played over the same rest of season
d = d.sort("gsis_id", "season", "gw").with_columns(rest_played=c("played").cast(pl.Float64).reverse().cum_sum().reverse().over("gsis_id", "season"))
d = d.with_columns((pl.when(c("rest_played") > 0).then(c(f"ros_{k}") * c("n_rem") / c("rest_played"))).alias(f"gp_{k}") for k in ("targets", "carries", "opps"))

boards = {t: Y.load_board(t, "rest") for t in ("rushing", "receiving")}
keys = {t: b.features.select(*b.keys) for t, b in boards.items()}
board_union = pl.concat(list(keys.values())).unique()


def refit(pred, col, rows_d, truth):
    """Walk-forward straight line (plus position intercepts) of the outcome on the column, fit on earlier seasons' same rows."""
    x = pred.select(*B.KEYS, x=c(col)).join(rows_d.select(*B.KEYS, "season", "pos", truth), on=B.KEYS).drop_nulls()
    poss = sorted(x["pos"].unique().to_list())
    out = []
    for s in range(2017, 2025):
        tr, te = x.filter(c("season") < s), x.filter(c("season") == s)
        X = lambda f: np.column_stack([f["x"].to_numpy()] + [(f["pos"] == p).cast(pl.Float64).to_numpy() for p in poss])  # noqa: E731
        b = np.linalg.lstsq(X(tr), tr[truth].to_numpy(), rcond=None)[0]
        out.append(te.select(*B.KEYS, pl.Series(col, X(te) @ b)))
    return pl.concat(out)


def score(label, side, rows_keys=None, pos=None, line=False, unit="ros", years=range(2019, 2025), min_left=True):
    truth, col = f"{unit}_{side}", f"{side}_pred"
    rd = d if rows_keys is None else d.join(rows_keys, on=B.KEYS, how="semi")
    if pos:
        rd = rd.filter(c("pos").is_in(pos))
    if min_left:
        rd = rd.filter(c("ros_ok"))
    a, b = rec, r2
    if line:
        a, b = refit(rec, col, rd, truth), refit(r2, col, rd, truth)
    g, lo, hi, per = R.gain_table(a, b, rd, c("season").is_in(list(years)), col, truth, 0)
    say(f"  {label:52s} {side:8s}: {pct(g)} ({pct(lo)} to {pct(hi)}) [" + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items()) + "]")
    CSV.extend({"test": label, "side": side, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g} for s, v in per.items())


say("== opportunities, reconciled against R2, one change at a time (2019-2024)")
for side in ("opps", "carries", "targets"):
    score("1 own target: all rows, 4+ games left", side)
    score("2 own rows, straight line refit of each column", side, line=True)
    score("3 own rows, per game played", side, unit="gp")
    score("4 own rows, per game played, refit", side, unit="gp", line=True)
for t, side, pos in (("rushing", "carries", ["RB", "FB"]), ("receiving", "targets", None)):
    say(f"\n== the {t} board's rows ({side})")
    k = keys[t]
    score("5 board rows", side, rows_keys=k, min_left=False)
    score("6 board rows, refit", side, rows_keys=k, line=True, min_left=False)
    score("7 board rows, per game played", side, rows_keys=k, unit="gp", min_left=False)
    score("8 board rows, per game played, refit", side, rows_keys=k, unit="gp", line=True, min_left=False)
    score("9 board rows, refit, 4+ games left", side, rows_keys=k, line=True)
    score("10 board rows, refit, 2017-2018", side, rows_keys=k, line=True, years=(2017, 2018), min_left=False)
    if pos:
        score("11 all RB rows (not just the board's), refit", side, pos=pos, line=True)

say("\n== the boards themselves (yards), reconciled column in place of R2's, beside participation, split by rows")
for t, side in (("rushing", "carries"), ("receiving", "targets")):
    b = boards[t]
    jj = r2.select(*B.KEYS, x_r2=c(f"{side}_pred")).join(rec.select(*B.KEYS, x_new=c(f"{side}_pred")), on=B.KEYS)
    feats = b.features.join(jj, on=b.keys, how="left").with_columns(c(k).fill_null(c(k).median()) for k in ("x_r2", "x_new"))
    f2 = b.forecast(("participation",), extra=["x_r2"], feats=feats)
    fn = b.forecast(("participation",), extra=["x_new"], feats=feats)
    info = d.select(*B.KEYS, "n_rem", "pos")
    for lab, rows in (("every board row", None), ("4+ games left", info.filter(c("n_rem") >= 4)), ("1-3 games left", info.filter(c("n_rem") < 4))):
        g = Y.gain(fn, f2, b.keys, None if rows is None else rows.select(b.keys))
        say(f"  {t:9s} {lab:16s}: {pct(g.share)} ({pct(g.lo)} to {pct(g.hi)}), {g.rows:,} rows")

say("\n== added after the results above: the board's own lasso and inputs, with the outcome swapped to opportunities per team game")
import dataclasses  # noqa: E402

for t, side in (("rushing", "carries"), ("receiving", "targets")):
    b = boards[t]
    out = b.outcomes.join(d.select(*B.KEYS, new_y=f"ros_{side}"), on=b.keys, how="inner").with_columns(y="new_y").drop("new_y")
    b2 = dataclasses.replace(b, outcomes=out, preds={})
    jj = r2.select(*B.KEYS, x_r2=c(f"{side}_pred")).join(rec.select(*B.KEYS, x_new=c(f"{side}_pred")), on=B.KEYS)
    feats = b.features.join(jj, on=b.keys, how="left").with_columns(c(k).fill_null(c(k).median()) for k in ("x_r2", "x_new"))
    for added in (("participation",), ()):
        f2 = b2.forecast(added, extra=["x_r2"], feats=feats)
        fn = b2.forecast(added, extra=["x_new"], feats=feats)
        g = Y.gain(fn, f2, b.keys)
        per = fn.select(*b.keys, "season", "y", n="mean").join(f2.select(*b.keys, o="mean"), on=b.keys).group_by("season").agg(a=((c("n") - c("y")) ** 2).sum(), bb=((c("o") - c("y")) ** 2).sum()).sort("season")
        lab = f"{t} board, outcome = {side}, {'beside participation' if added else 'crude inputs only'}"
        say(f"  {lab:66s}: {pct(g.share)} ({pct(g.lo)} to {pct(g.hi)}) [" + " ".join(f"{s % 100:02d}:{100 * (1 - a / bb):+.2f}" for s, a, bb in per.iter_rows()) + "]")
        CSV.extend({"test": lab, "side": side, "season": s, "gain_pct": 100 * (1 - a / bb), "pooled_pct": 100 * g.share} for s, a, bb in per.iter_rows())
pl.DataFrame(CSV).write_csv("projects/retro/batches/n15_i530_seasons.csv")
open("projects/retro/batches/n15_i530.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")
