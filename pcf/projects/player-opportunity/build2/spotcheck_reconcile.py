# ruff: noqa: E501
"""The CEO's spot-check (2026-12-06): where does I149's sign flip? Run from pcf/ -> spotcheck_reconcile.txt"""
import json
import numpy as np
import polars as pl
from pcf.composites.player_opportunity import build as B, frame as F, model as M, ros as R

c = pl.col
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
r2 = pl.read_parquet(F.cache_dir() / "ros_r2.parquet"); r3 = pl.read_parquet(F.cache_dir() / "ros_r3.parquet")
test = list(range(2019, 2025)); rr = c("season").is_in(test) & c("ros_ok")
j = r2.join(r3.rename({"targets_pred": "t3", "carries_pred": "c3", "opps_pred": "o3"}), on=B.KEYS).join(d.select(*B.KEYS, "season", "week", "team", "pos", "rest_snap_f", "p_si", "ros_targets", "ros_carries", "ros_opps", "ros_ok", "team_targets_sat", "team_carries_sat", "team_season", "gw", "played", "ros_snap_share"), on=B.KEYS)
# ---- one team-game end to end: 2023 week 5, the team whose reconciliation moved most (targets)
k = R.skill_share(d, range(2016, 2023))
print(f"kappa (training seasons 2016-2022): targets {k['targets']:.3f}, carries {k['carries']:.3f}")
g = j.filter((c("season") == 2023) & (c("week") == 5)).with_columns(mv=(c("t3") - c("targets_pred")).abs())
tg = g.group_by("game_id", "team").agg(s=c("mv").sum()).sort("s", descending=True)
for idx in (0, 7):
    gid, team = tg.row(idx)[:2]
    x = g.filter((c("game_id") == gid) & (c("team") == team)).sort("targets_pred", descending=True)
    T = float(x["team_targets_sat"][0])
    print(f"\n-- {gid}, {team}: team targets forecast per game {T:.1f}; kappa x T = {k['targets'] * T:.2f}; players' forecasts sum {x['targets_pred'].sum():.2f} -> {x['t3'].sum():.2f}; their actual ROS targets per game sum {x['ros_targets'].sum():.2f}")
    print(f"   {'pos':3s} {'rest snap fcst':>14s} {'R2':>6s} {'R3':>6s} {'actual':>7s}  (targets per team game over the rest of the season)")
    for r in x.head(12).iter_rows(named=True):
        print(f"   {r['pos']:3s} {r['rest_snap_f']:14.2f} {r['targets_pred']:6.2f} {r['t3']:6.2f} {r['ros_targets']:7.2f}")
    print(f"   rows on the roster {x.height}; with a forecast under 0.3 targets: {x.filter(c('targets_pred') < 0.3).height} (their R2 sum {x.filter(c('targets_pred') < 0.3)['targets_pred'].sum():.2f}, actual {x.filter(c('targets_pred') < 0.3)['ros_targets'].sum():.2f})")
# ---- the gap before reconciling
gap = j.filter(rr).group_by("game_id", "team").agg(sp=c("targets_pred").sum(), T=c("team_targets_sat").first(), act=c("ros_targets").sum()).with_columns(gap=c("sp") - k["targets"] * c("T"), act_gap=c("act") - k["targets"] * c("T"))
print(f"\nthe gap Σ players' R2 targets − κT: mean {gap['gap'].mean():+.2f} per team-game (sd {gap['gap'].std():.2f}); the actual rostered players' ROS targets − κT: mean {gap['act_gap'].mean():+.2f} (sd {gap['act_gap'].std():.2f})")
# ---- the sign by row type
print("\n== R3 against R2 on opportunities, by the row's usage (his rest-of-season snap forecast)")
def gn(rows, a="o3", b="opps_pred"):
    x = j.filter(rows)
    ea, eb = ((x[a] - x["ros_opps"]) ** 2).to_numpy(), ((x[b] - x["ros_opps"]) ** 2).to_numpy()
    g_ = M.gain(ea, eb, x["team_season"].to_numpy(), 0)
    return f"{pct(g_[0])} ({pct(g_[1])} to {pct(g_[2])}), n {x.height:,}, share of R2's squared error {100 * eb.sum() / ((j.filter(rr)['opps_pred'] - j.filter(rr)['ros_opps']) ** 2).sum():.1f}%"
for lab, cond in (("all rows", rr), ("rest snap forecast >= 0.3 (regulars)", rr & (c("rest_snap_f") >= 0.3)), ("rest snap forecast < 0.3", rr & (c("rest_snap_f") < 0.3)), ("rest snap forecast >= 0.5", rr & (c("rest_snap_f") >= 0.5)), ("rest snap forecast 0.1-0.3", rr & c("rest_snap_f").is_between(0.1, 0.3)), ("rest snap forecast < 0.1", rr & (c("rest_snap_f") < 0.1))):
    print(f"  {lab:40s}: {gn(cond)}")
for pos in ("RB", "WR", "TE"):
    print(f"  {pos} regulars (>= 0.3): {gn(rr & (c('rest_snap_f') >= 0.3) & (c('pos') == pos))}")
# the mechanism: does reconciliation add to low rows? mean change by usage
for lab, cond in (("regulars", rr & (c("rest_snap_f") >= 0.3)), ("low usage", rr & (c("rest_snap_f") < 0.3))):
    x = j.filter(cond)
    print(f"  {lab}: mean R2 {x['opps_pred'].mean():.3f}, mean R3 {x['o3'].mean():.3f}, mean actual {x['ros_opps'].mean():.3f}")
# ---- the alternative (New 2): reconcile only the regulars
alt = j.with_columns(oa=pl.when(c("rest_snap_f") >= 0.3).then(c("o3")).otherwise(c("opps_pred")))
x = alt.filter(rr); ea, eb = ((x["oa"] - x["ros_opps"]) ** 2).to_numpy(), ((x["opps_pred"] - x["ros_opps"]) ** 2).to_numpy()
g_ = M.gain(ea, eb, x["team_season"].to_numpy(), 0)
print(f"\nalternative: reconcile only rows with a rest snap forecast >= 0.3 (the others stay at R2), against R2, all rows: {pct(g_[0])} ({pct(g_[1])} to {pct(g_[2])}); per season " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in M.by_season(ea, eb, x["season"].to_numpy()).items()))
# ---- the board's unit: yards, regulars (participation chance >= 50% proxy)
print("\nthe boards score yards per game of rows with participation's chance of a snap >= 50%: regulars. The same row set on opportunities above (>= 0.5 rest snap forecast) is the nearest check; targets and carries separately:")
for col, a, b, truth in (("targets", "t3", "targets_pred", "ros_targets"), ("carries", "c3", "carries_pred", "ros_carries")):
    for lab, cond in (("rest snap >= 0.3", rr & (c("rest_snap_f") >= 0.3)), ("rest snap < 0.3", rr & (c("rest_snap_f") < 0.3))):
        x = j.filter(cond); ea, eb = ((x[a] - x[truth]) ** 2).to_numpy(), ((x[b] - x[truth]) ** 2).to_numpy()
        gg = M.gain(ea, eb, x["team_season"].to_numpy(), 0)
        print(f"  {col:8s} {lab:18s}: {pct(gg[0])} ({pct(gg[1])} to {pct(gg[2])})")
# ---- post hoc: does C + the team volume forecast match R2? (the simpler form of what beat the control)
d2 = d.with_columns(cnt_t=c("targets_r8") * c("r0_frac"), cnt_c=c("carries_r8") * c("r0_frac"), ratio_t=c("targets_r8") * c("rest_snap_f") / c("snap_r8").clip(0.05), ratio_c=c("carries_r8") * c("rest_snap_f") / c("snap_r8").clip(0.05))
out = None
for y, kk in (("targets", "t"), ("carries", "c")):
    w = M.walk(d2, f"ros_{y}", [f"cnt_{kk}", "rest_snap_f", f"ratio_{kk}", f"team_{y}_sat", "nohist"], test, 2016, train_where=c("ros_ok")).select(*B.KEYS, c("pred").alias(f"{y}_pred"))
    out = w if out is None else out.join(w, on=B.KEYS)
Ct = out.with_columns(opps_pred=c("targets_pred") + c("carries_pred"))
print("\n== post hoc (not in the odds): the control plus the team's Saturday volume forecast (C+TV) against R2 and against C")
for a_, b_, lab in ((Ct, r2, "C+TV against R2"), (r2, Ct, "R2 against C+TV")):
    for col, truth in (("opps_pred", "ros_opps"),):
        gg = R.gain_table(a_, b_, d, rr, col, truth, 0); print(f"  {lab}: {pct(gg[0])} ({pct(gg[1])} to {pct(gg[2])}) " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in gg[3].items()))
Ct.write_parquet(F.cache_dir() / "ros_ctv.parquet")
# ---- the alternative (post hoc): kappa fit on the rows' own rest-of-season targets, not the one game's share
print("\n== alternative: kappa from the forecast's own target (rows' rest-of-season totals over the team's forecast), earlier seasons only")
def row_kappa(seasons):
    g = d.filter(c("season").is_in(list(seasons)) & c("ros_ok"))
    out = {}
    for y in ("targets", "carries"):
        t = g.group_by("game_id", "team").agg(s=c(f"ros_{y}").sum(), T=c(f"team_{y}_sat").first())
        out[y] = float(t["s"].sum() / t["T"].sum())
    return out
parts = []
for s in test:
    part = r2.join(d.select(*B.KEYS, "season"), on=B.KEYS).filter(c("season") == s)
    tr = r2.join(d.select(*B.KEYS, "season", "ros_ok", "ros_targets", "ros_carries"), on=B.KEYS).filter((c("season") < s) & c("ros_ok"))
    kap = row_kappa(range(2016, s))
    wts = {y: R.var_params(tr[f"ros_{y}"].to_numpy(), tr[f"{y}_pred"].to_numpy()) for y in R.SKILL}
    parts.append(R.reconcile(part.drop("season"), d, {y: c(f"team_{y}_sat") for y in R.SKILL}, kap, wts, "mint"))
    print(f"  {s}: kappa targets {kap['targets']:.3f}, carries {kap['carries']:.3f}")
rk = pl.concat(parts).rename({"opps_rec": "opps_pred"})
gg = R.gain_table(rk, r2, d, rr, "opps_pred", "ros_opps", 0)
print(f"row-kappa reconciliation against R2, opportunities: {pct(gg[0])} ({pct(gg[1])} to {pct(gg[2])}) " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in gg[3].items()))
gg = R.gain_table(rk, r3.rename({"opps_pred": "opps_pred"}), d, rr, "opps_pred", "ros_opps", 0)
print(f"row-kappa against the shipped-style reconciliation (R3): {pct(gg[0])} ({pct(gg[1])} to {pct(gg[2])})")
rk.write_parquet(F.cache_dir() / "ros_r3k.parquet")
