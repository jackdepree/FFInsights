# ruff: noqa: E501
"""N24 g1, I591: a receiver's (back's) VOE job value beside his own efficiency in next season's targets (carries).
Bets: N24_g1_bets.md. Run from pcf/: PYTHONPATH=src PCF_DATA_DIR=<main>/pcf/data python projects/retro/batches/n24_g1_i591.py"""
from __future__ import annotations

import numpy as np
import polars as pl

import n24_g1_common as K  # noqa: F401  (seal)
from n17_common import read_to_last
from pcf.composites.player_opportunity import season as S
from pcf.experts.voe import data as VD
from pcf.experts.voe import values as V

c = pl.col
out = K.Out("n24_g1_i591")
WALKS = list(range(2018, 2025))
TEST = list(range(2019, 2025))
SIDES = {"targets": ("receiver", "receiver_player_id", 1), "carries": ("back", "rusher_player_id", 0)}
d = K.rows()
x = S.frame(d)
p = read_to_last(VD.cache_dir() / "outcomes.parquet")

for y, (job, idcol, is_pass) in SIDES.items():
    part = p.filter(c("pass") == is_pass)
    jv = V.value(V.epa_xn(part, idcol, "sresid"), V.K[job], True)
    eff = part.drop_nulls(idcol).group_by(gsis_id=c(idcol), season=c("season")).agg(e=c("epa").mean())
    for f, col, name in ((jv, "v", f"jv_{y}"), (eff, "e", f"eff_{y}")):
        f = f.select("gsis_id", season=(c("season") + 1).cast(x["season"].dtype), **{name: c(col)})
        x = x.join(f, on=["gsis_id", "season"], how="left").with_columns(c(name).fill_null(0.0))


def n1(y):
    return [f"o1_{y}", f"o2_{y}", "has2", "yrs", "gp1"]


def run(xx, y, extra, truth=None, shuffle=(), seed=0):
    return S.walk(xx, d, truth or f"y_{y}", n1(y) + extra, WALKS, 2017, shuffle=shuffle, seed=seed)


def errs(a, b, y, truth=None):
    t = truth or f"y_{y}"
    j = a.select("gsis_id", "season", "team_season", a="pred", t=t).join(b.select("gsis_id", "season", b="pred"), on=["gsis_id", "season"])
    j = j.filter(c("season").is_in(TEST))
    return ((j["a"] - j["t"]) ** 2).to_numpy(), ((j["b"] - j["t"]) ** 2).to_numpy(), j["team_season"].to_numpy(), j["season"].to_numpy()


def score(parts):
    ea, eb, cl, ss = (np.concatenate(v) for v in zip(*parts, strict=True))
    g, lo, hi = K.M.gain(ea, eb, cl, K.SEED)
    return g, lo, hi, K.M.by_season(ea, eb, ss)


out("== N24 g1, I591: next season's targets and carries per team game, N1's walk (2019-2024), with job values")
out(f"next-season rows {x.height:,}; test rows {x.filter(c('season').is_in(TEST)).height:,}")
W = {}
for y in SIDES:
    W["n1", y] = run(x, y, [])
    W["eff", y] = run(x, y, [f"eff_{y}"])
    W["both", y] = run(x, y, [f"eff_{y}", f"jv_{y}"])
    W["jv", y] = run(x, y, [f"jv_{y}"])


def report(label, a, b):
    per = {y: score([errs(W[a, y], W[b, y], y)]) for y in SIDES}
    pool = score([errs(W[a, y], W[b, y], y) for y in SIDES])
    out(f"\n== {label}")
    for y in SIDES:
        out(f"  {y}: {K.txt(per[y])}; seasons {K.seas(per[y][3])}")
    out(f"  pooled: {K.txt(pool)}; seasons {K.seas(pool[3])}")
    return pool


report("efficiency alone beside N1 (N1+eff over N1)", "eff", "n1")
main = report("the bet: N1+eff+job value over N1+eff", "both", "eff")
report("job value in place of efficiency (N1+jv over N1+eff)", "jv", "eff")
report("N1+eff+jv over N1 alone", "both", "n1")

out("\n-- 19 copies (the job value moved among players of the same season and position)")
cop = []
for k in range(K.COPIES):
    parts = []
    for y in SIDES:
        w = run(x, y, [f"eff_{y}", f"jv_{y}"], shuffle=[f"jv_{y}"], seed=K.SEED + k)
        parts.append(errs(w, W["eff", y], y))
    cop.append(score(parts)[0])
out(f"  copies' gains over N1+eff, pooled: best {K.pct(max(cop))}, mean {K.pct(np.mean(cop))}")

out("\n== W37 planted check (a shuffled twin of the job value planted into next season's rate, sized to 2% of the base's squared error)")
for y in SIDES:
    xt = K.M.shuffle_within(x, [f"jv_{y}"], ["season", "pos"], K.SEED + 999)
    tw = x.select("gsis_id", "season").with_columns(tw=xt[f"jv_{y}"])
    xt = x.join(tw, on=["gsis_id", "season"]).with_columns(tw=c("tw") - c("tw").mean().over("pos"))
    mse = float(errs(W["eff", y], W["eff", y], y)[0].mean())
    delta = float(np.sqrt(0.02 * mse) / xt.filter(c("season").is_in(TEST))["tw"].std())
    for dl, tag in ((delta, "planted"), (0.0, "nothing planted")):
        xp = xt.with_columns((c(f"y_{y}") + dl * c("tw")).alias("y_p"))
        a = run(xp, y, [f"eff_{y}", "tw"], truth="y_p")
        b = run(xp, y, [f"eff_{y}"], truth="y_p")
        out(f"  {y}, {tag} (delta {dl:.3f}): recovered {K.txt(score([errs(a, b, y, truth='y_p')]))}")

pos = sum(v > 0 for v in main[3].values())
ok = main[0] >= 0.003 and main[1] > 0 and main[0] > max(cop) and pos >= 4
out("\n== Verdict against the pass rule (>= +0.3% pooled, 90% above zero, beats 19 copies, 4 of 6 seasons)")
out(f"  {K.pct(main[0])}, lo {K.pct(main[1])}, copies' best {K.pct(max(cop))}, seasons positive {pos}/6 -> {'PASS' if ok else 'does not pass'}")

out("\n== Added after the result (not the bet): is it the shrinkage and three-season pooling rather than the job value?")
for y, (job, idcol, is_pass) in SIDES.items():
    part = p.filter(c("pass") == is_pass)
    se = V.value(V.epa_xn(part, idcol, "epa"), V.K[job], True).select("gsis_id", season=(c("season") + 1).cast(x["season"].dtype), **{f"sh_{y}": c("v")})
    x = x.join(se, on=["gsis_id", "season"], how="left").with_columns(c(f"sh_{y}").fill_null(0.0))
    W["sh", y] = run(x, y, [f"sh_{y}"])
    W["shjv", y] = run(x, y, [f"sh_{y}", f"jv_{y}"])
    out(f"  {y}: job value and shrunk pooled raw EPA per chance correlate r = {np.corrcoef(x[f'jv_{y}'], x[f'sh_{y}'])[0, 1]:.2f}")
report("shrunk, pooled raw EPA a chance over my efficiency term (N1+sh over N1+eff)", "sh", "eff")
report("job value beside the shrunk pooled EPA (N1+sh+jv over N1+sh)", "shjv", "sh")
out.save()
