# ruff: noqa: E501
"""N24 g1, I540 (R2 beside his recent counts) and I541 (the reconciled column in place of R2). Bets: N24_g1_bets.md.
Run from pcf/: PYTHONPATH=src PCF_DATA_DIR=<main>/pcf/data python projects/retro/batches/n24_g1_i540_i541.py"""
from __future__ import annotations

import numpy as np
import polars as pl

import n24_g1_common as K
from n24_g1_common import KEYS, SIDES, c, pct, txt

out = K.Out("n24_g1_i540_i541")
d = K.rows()
r2, r3 = K.r2_r3(d)
base = d.select(*KEYS, "season", "gw", "pos", "targets_r8", "carries_r8", "r0_frac")
base = base.with_columns(cnt_targets=c("targets_r8") * c("r0_frac"), cnt_carries=c("carries_r8") * c("r0_frac"))
cols = base.join(r2.select(*KEYS, **{f"r2_{y}": c(f"{y}_pred") for y in SIDES}), on=KEYS, how="left")
cols = cols.join(r3.select(*KEYS, **{f"r3_{y}": c(f"{y}_rec") for y in SIDES}), on=KEYS, how="left")
cols = cols.with_columns(c(f"{k}_{y}").fill_null(0.0) for k in ("r2", "r3") for y in SIDES)
cols = cols.with_columns((c(f"r3_{y}") - c(f"r2_{y}")).alias(f"adj_{y}") for y in SIDES)
D = d.join(cols.select(*KEYS, *[x for x in cols.columns if x.startswith(("cnt_", "r2_", "r3_", "adj_"))]), on=KEYS)
SH = ["season", "gw", "pos"]




def walk(df, y, feats, truth=None, test=K.TEST + K.EARLY):
    w = K.M.walk(df, truth or f"ros_{y}", feats, test, 2016, train_where=c("ros_ok"))
    return w.select(*KEYS, pred="pred")


def shuf(df, cols, seed):
    return K.M.shuffle_within(df, cols, SH, seed)


def sc(a, b, y, df=D, seasons=K.TEST, truth=None):
    t = truth or f"ros_{y}"
    j = a.select(*KEYS, a="pred").join(b.select(*KEYS, b="pred"), on=KEYS).join(df.select(*KEYS, "season", "team_season", "ros_ok", t), on=KEYS)
    j = j.filter(c("ros_ok") & c("season").is_in(seasons)).drop_nulls()
    ea, eb = ((j["a"] - j[t]) ** 2).to_numpy(), ((j["b"] - j[t]) ** 2).to_numpy()
    g, lo, hi = K.M.gain(ea, eb, j["team_season"].to_numpy(), K.SEED)
    return (g, lo, hi, K.M.by_season(ea, eb, j["season"].to_numpy()), ea, eb, j["team_season"].to_numpy())


def pooled(parts):
    ea = np.concatenate([p[4] for p in parts]); eb = np.concatenate([p[5] for p in parts]); cl = np.concatenate([p[6] for p in parts])
    g, lo, hi = K.M.gain(ea, eb, cl, K.SEED)
    return g, lo, hi


out("== N24 g1: I540 and I541 (test seasons 2019-2024; earlier 2017-2018 as the check)")
out(f"rows {D.height:,}; ros_ok test rows {D.filter(c('ros_ok') & c('season').is_in(K.TEST)).height:,}")
P = {}  # (name, y) -> walk output
for y in SIDES:
    P["R2", y] = pl.read_parquet(K.SCRATCH / "r2.parquet").select(*KEYS, pred=c(f"{y}_pred"))
    P["R3", y] = r3.select(*KEYS, pred=c(f"{y}_rec"))
    P["R2refit", y] = walk(D, y, [f"r2_{y}"])
    P["R3refit", y] = walk(D, y, [f"r3_{y}"])
    P["I540", y] = walk(D, y, [f"r2_{y}", f"cnt_{y}"])
    P["I541", y] = walk(D, y, [f"r3_{y}", f"cnt_{y}"])
    P["R3+adj", y] = walk(D, y, [f"r2_{y}", f"adj_{y}"])  # extra reading: what R3's adjustment adds beside R2 alone

out("\n== Base scores for scale: R2 as shipped, refit, R3, and the counts' own forms")
for y in SIDES:
    for nm, a, b in (("R2refit over R2", "R2refit", "R2"), ("R3 over R2 (as shipped)", "R3", "R2"), ("R3refit over R3", "R3refit", "R3")):
        out(f"{y}: {nm}: {txt(sc(P[a, y], P[b, y], y))}")

out("\n== I540: R2 beside his recent counts")
res540 = {}
for y in SIDES:
    for nm, b in (("over R2 as shipped (the bet)", "R2"), ("over R2 refit alone (clean control)", "R2refit")):
        g = sc(P["I540", y], P[b, y], y)
        res540[y, b] = g
        e = sc(P["I540", y], P[b, y], y, seasons=K.EARLY)
        out(f"{y}: {nm}: {txt(g)}; seasons {K.seas(g[3])}; earlier 2017-18 {txt(e)}")
pp = pooled([res540[y, "R2"] for y in SIDES])
out(f"pooled (targets+carries squared errors added), over R2 as shipped: {pct(pp[0])} (90% {pct(pp[1])} to {pct(pp[2])})")
out("\n-- 19 copies (the counts moved within season, game week and position)")
cop = {y: [] for y in SIDES}
for k in range(K.COPIES):
    Dc = shuf(D, ["cnt_targets", "cnt_carries"], K.SEED + k)
    for y in SIDES:
        w = walk(Dc, y, [f"r2_{y}", f"cnt_{y}"], test=K.TEST)
        cop[y].append(sc(w, P["R2", y], y, df=D)[0])
for y in SIDES:
    out(f"{y}: copies' gains over R2 as shipped: best {pct(max(cop[y]))}, mean {pct(np.mean(cop[y]))}")

out("\n== I541: the reconciled column in place of R2 in I540's fit")
res541 = {}
for y in SIDES:
    g = sc(P["I541", y], P["I540", y], y)
    res541[y] = g
    e = sc(P["I541", y], P["I540", y], y, seasons=K.EARLY)
    out(f"{y}: I541 over I540: {txt(g)}; seasons {K.seas(g[3])}; earlier {txt(e)}")
    g2 = sc(P["I541", y], P["R2", y], y)
    out(f"{y}: I541 over R2 as shipped: {txt(g2)}")
    g3 = sc(P["R3+adj", y], P["R2refit", y], y)
    out(f"{y}: (extra) R3's adjustment beside R2, over R2 refit alone: {txt(g3)}")
p541 = pooled([res541[y] for y in SIDES])
out(f"pooled I541 over I540: {pct(p541[0])} (90% {pct(p541[1])} to {pct(p541[2])})")
out("\n-- 19 copies (R3's adjustment moved among players of the same week and position)")
cop541 = {y: [] for y in SIDES}
for k in range(K.COPIES):
    Dc = shuf(D, ["adj_targets", "adj_carries"], K.SEED + 100 + k)
    for y in SIDES:
        Dc2 = Dc.with_columns((c(f"r2_{y}") + c(f"adj_{y}")).alias(f"r3c_{y}"))
        w = walk(Dc2, y, [f"r3c_{y}", f"cnt_{y}"], test=K.TEST)
        cop541[y].append(sc(w, P["I540", y], y, df=D)[0])
for y in SIDES:
    out(f"{y}: copies' gains over I540: best {pct(max(cop541[y]))}, mean {pct(np.mean(cop541[y]))}")

out("\n== W37 planted check (a shuffled twin planted into the truth, sized to 2% of R2's squared error)")
for label, colname, feat_of, base_name in (("I540 counts", "cnt", lambda y: [f"r2_{y}", "TW"], "R2refit"),
                                         ("I541 adjustment", "adj", lambda y: [f"r2_{y}", "TW"], "R2refit")):
    for y in SIDES:
        Dt = shuf(D, [f"{colname}_{y}"], K.SEED + 999).with_columns(c(f"{colname}_{y}").alias("TW"))
        Dt = Dt.with_columns((c("TW") - c("TW").mean().over("pos")).alias("TWc"))
        j = Dt.filter(c("ros_ok") & c("season").is_in(K.TEST))
        mse = float(((j[f"ros_{y}"] - j[f"r2_{y}"]) ** 2).mean())
        delta = float(np.sqrt(0.02 * mse) / j["TWc"].std())
        for dl, tag in ((delta, "planted"), (0.0, "nothing planted")):
            Dp = Dt.with_columns((c(f"ros_{y}") + dl * c("TWc")).alias("ros_p"))
            wn = walk(Dp, y, feat_of(y), truth="ros_p", test=K.TEST)
            wb = walk(Dp, y, [f"r2_{y}"], truth="ros_p", test=K.TEST)
            g = sc(wn, wb, y, df=Dp, truth="ros_p")
            out(f"  {label}, {y}, {tag} (delta {dl:.3f}): recovered {txt(g)}")

# ---- verdicts
out("\n== Verdicts against the pass rules (N24_g1_bets.md)")
ok540 = []
for y in SIDES:
    g = res540[y, "R2"]
    pos = sum(v > 0 for v in g[3].values())
    ok = g[0] >= 0.005 and g[1] > 0 and g[0] > max(cop[y]) and pos >= 4
    ok540.append(ok)
    out(f"I540 {y}: gain {pct(g[0])}, lo {pct(g[1])}, copies' best {pct(max(cop[y]))}, seasons positive {pos}/6 -> {'pass' if ok else 'not pass'}")
out(f"I540: {'PASS' if all(ok540) else 'does not pass the rule'}")
ok541 = pooled_pos = sum(1 for s in K.TEST if np.mean([res541[y][3][s] for y in SIDES]) > 0)
r = p541[0] >= 0.003 and p541[1] > 0 and p541[0] > max(max(cop541[y]) for y in SIDES) and pooled_pos >= 4
out(f"I541: pooled {pct(p541[0])}, lo {pct(p541[1])}, copies' best {pct(max(max(cop541[y]) for y in SIDES))}, seasons positive {pooled_pos}/6 -> {'PASS' if r else 'does not pass the rule'}")
out.save()
