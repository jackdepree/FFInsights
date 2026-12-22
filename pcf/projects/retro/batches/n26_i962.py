# ruff: noqa: E501
"""N26, I962: shrunk three-season efficiency in the rest-of-season and next-season forecasts of targets and carries.
Rules: N26_bets.md. Run from pcf/: PYTHONPATH=src PCF_DATA_DIR=<main>/pcf/data N24_SCRATCH=<scratch> python projects/retro/batches/n26_i962.py"""

from __future__ import annotations

import glob

import numpy as np
import polars as pl

import n26_common as N  # noqa: F401  (seal)
import n24_g1_common as K
from pcf.composites.player_opportunity import season as S
from pcf.experts.voe import data as VD
from pcf.experts.voe import values as V

c = pl.col
out = N.Out("n26_i962")
SIDES = {"targets": ("receiver", "receiver_player_id", 1), "carries": ("back", "rusher_player_id", 0)}
out(f"== N26, I962. Started {N.now()}")

d = K.rows()
p = pl.scan_parquet(VD.cache_dir() / "plays.parquet").filter(c("season") <= N.LAST).collect()
oc = pl.scan_parquet(VD.cache_dir() / "outcomes.parquet").filter(c("season") <= N.LAST).collect()


def eff_table(plays, y):
    """The column by player and target season (the three seasons before it)."""
    job, idcol, is_pass = SIDES[y]
    part = plays.filter(c("pass") == is_pass)
    return V.value(V.epa_xn(part, idcol, "epa"), V.K[job], True).select("gsis_id", season=c("season") + 1, **{f"sh_{y}": c("v")})


E = {y: eff_table(p, y) for y in SIDES}
for y in SIDES:  # the 2010+ plays table gives the same column as N24's 2016+ outcomes table where both have three seasons
    j = E[y].join(eff_table(oc, y), on=["gsis_id", "season"], suffix="_n24").filter(c("season") >= 2019)
    out(f"  {y}: column against N24's (seasons 2019+), largest difference {float((j[f'sh_{y}'] - j[f'sh_{y}_n24']).abs().max()):.6f} on {j.height} player-seasons")

# ====================================================================== (a) rest of season
out("\n== (a) rest of season: R2 + column against R2 refit alone, test 2019-2024")
r2, _ = K.r2_r3(d)
saved = pl.read_parquet(glob.glob(str(N.data_dir() / "outputs" / "player-opportunity" / "ros" / "*" / "history.parquet"))[0])
for y in SIDES:
    j = saved.filter(c("quantity") == f"ros_{y}").select(*K.KEYS, s="mean").join(r2.select(*K.KEYS, r=c(f"{y}_pred")), on=K.KEYS)
    j = j.filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= N.LAST)
    out(f"  R2 refit here against the saved shipped history, {y}: mean absolute difference {float((j['s'] - j['r']).abs().mean()):.5f} per game on {j.height:,} rows")

base = d.select(*K.KEYS, "season").join(r2.select(*K.KEYS, "targets_pred", "carries_pred"), on=K.KEYS)
for y in SIDES:
    base = base.join(E[y], on=["gsis_id", "season"], how="left").with_columns(c(f"sh_{y}").fill_null(0.0))


def ros_fit(extra, y, feats, truth=None, dd=None, test=K.TEST):
    return K.stack(d if dd is None else dd, extra, y, feats, test=test)


def ros_err(a, b, y, seasons, truth=None, dd=None):
    t = truth or f"ros_{y}"
    j = a.select(*K.KEYS, a=c("pred")).join(b.select(*K.KEYS, b=c("pred")), on=K.KEYS)
    j = j.join((d if dd is None else dd).select(*K.KEYS, "season", "team_season", "ros_ok", t), on=K.KEYS)
    j = j.filter(c("ros_ok") & c("season").is_in(seasons)).drop_nulls(["a", "b", t])
    return ((j["a"] - j[t]) ** 2).to_numpy(), ((j["b"] - j[t]) ** 2).to_numpy(), j["team_season"].to_numpy(), j["season"].to_numpy()


def pooled(parts):
    return N.gain(*(np.concatenate(v) for v in zip(*parts, strict=True)))


W = {}
for y in SIDES:
    W["base", y] = ros_fit(base, y, [f"{y}_pred"], test=K.TEST + K.EARLY)
    W["new", y] = ros_fit(base, y, [f"{y}_pred", f"sh_{y}"], test=K.TEST + K.EARLY)
    W["ship", y] = base.select(*K.KEYS, pred=c(f"{y}_pred"))


def show(label, a, b, seasons, tag):
    per = {y: pooled([ros_err(W[a, y], W[b, y], y, seasons)]) for y in SIDES}
    pool = pooled([ros_err(W[a, y], W[b, y], y, seasons) for y in SIDES])
    out(f"  {label}: pooled {N.txt(pool)}; targets {N.txt(per['targets'])}; carries {N.txt(per['carries'])}")
    out(f"      seasons pooled {N.seas(pool[3])}")
    for k, v in (("pooled", pool), *per.items()):
        N.keep(out, f"{tag} {k}", v)
    return pool


main_ros = show("R2 + column over R2 refit alone", "new", "base", K.TEST, "ros vs refit")
ship = show("R2 + column over R2 as shipped", "new", "ship", K.TEST, "ros vs shipped")
refit = show("R2 refit alone over R2 as shipped (what the second line does by itself)", "base", "ship", K.TEST, "ros refit vs shipped")
show("earlier 2017-2018: R2 + column over R2 refit", "new", "base", K.EARLY, "ros early")

seasons_tbl = base.select("gsis_id", "season", "sh_targets", "sh_carries").unique(["gsis_id", "season"], maintain_order=True)
posn = d.select("gsis_id", "season", "pos").unique(["gsis_id", "season"], maintain_order=True)
seasons_tbl = seasons_tbl.join(posn, on=["gsis_id", "season"], how="left")
cop = []
for k in range(N.COPIES):
    sh = K.M.shuffle_within(seasons_tbl, ["sh_targets", "sh_carries"], ["season", "pos"], N.SEED + k)
    x = base.drop("sh_targets", "sh_carries").join(sh.drop("pos"), on=["gsis_id", "season"], how="left")
    cop.append(pooled([ros_err(ros_fit(x, y, [f"{y}_pred", f"sh_{y}"]), W["base", y], y, K.TEST) for y in SIDES])[0])
out(f"  19 copies (column moved among players of a season and position): best {N.pct(max(cop))}, mean {N.pct(np.mean(cop))}")

out("  planted (a shuffled twin of the column, 2% of the base's squared error), and nothing planted:")
twin = K.M.shuffle_within(seasons_tbl, ["sh_targets", "sh_carries"], ["season", "pos"], N.SEED + 999)
for y in SIDES:
    tw = d.select(*K.KEYS, "season", "pos").join(twin.select("gsis_id", "season", tw=f"sh_{y}"), on=["gsis_id", "season"], how="left")
    tw = tw.with_columns(tw=(c("tw") - c("tw").mean().over("pos")).fill_null(0.0))
    x = base.join(tw.select(*K.KEYS, "tw"), on=K.KEYS)
    mse = float(ros_err(W["base", y], W["base", y], y, K.TEST)[0].mean())
    sd = float(x.filter(c("season").is_in(K.TEST))["tw"].std())
    delta = float(np.sqrt(0.02 * mse) / sd)
    for dl, tag in ((delta, "planted"), (0.0, "nothing planted")):
        dd = d.join(tw.select(*K.KEYS, "tw"), on=K.KEYS, how="left").with_columns((c(f"ros_{y}") + dl * c("tw").fill_null(0.0)).alias(f"ros_{y}"))
        a = ros_fit(x, y, [f"{y}_pred", "tw"], dd=dd)
        b = ros_fit(x, y, [f"{y}_pred"], dd=dd)
        out(f"    {y}, {tag}: recovered {N.txt(pooled([ros_err(a, b, y, K.TEST, dd=dd)]))}")

n_pos = sum(v > 0 for v in main_ros[3].values())
ok_a = main_ros[0] >= 0.003 and main_ros[1] > 0 and main_ros[0] > max(cop) and n_pos >= 4 and ship[2] >= 0
out(f"  VERDICT (a) rest of season: {N.pct(main_ros[0])}, low end {N.pct(main_ros[1])}, copies' best {N.pct(max(cop))}, {n_pos}/6 seasons, over shipped {N.pct(ship[0])} -> {'PASS' if ok_a else 'does not pass'}")

# ====================================================================== (b) next season
out("\n== (b) next season over N1: 2019-2024 is a re-run of N24's number; 2016-2018 is new")
x = S.frame(d)
for y in SIDES:
    x = x.join(E[y].with_columns(c("season").cast(x["season"].dtype)), on=["gsis_id", "season"], how="left").with_columns(c(f"sh_{y}").fill_null(0.0))
out("  player-seasons with a non-zero column, by target season: " + " ".join(f"{s}:{v:.2f}" for s, v in x.group_by("season").agg(v=(c("sh_targets") != 0).mean()).sort("season").iter_rows()))


def n1(y):
    return [f"o1_{y}", f"o2_{y}", "has2", "yrs", "gp1"]


def run(xx, y, extra, walks, train_from, truth=None):
    return S.walk(xx, d, truth or f"y_{y}", n1(y) + extra, walks, train_from)


def err(a, b, y, seasons, truth=None):
    t = truth or f"y_{y}"
    j = a.select("gsis_id", "season", "team_season", a="pred", t=t).join(b.select("gsis_id", "season", b="pred"), on=["gsis_id", "season"])
    j = j.filter(c("season").is_in(seasons))
    return ((j["a"] - j["t"]) ** 2).to_numpy(), ((j["b"] - j["t"]) ** 2).to_numpy(), j["team_season"].to_numpy(), j["season"].to_numpy()


res = {}
for label, walks, train_from, seasons, tag in (("2019-2024", list(range(2019, 2025)), 2017, K.TEST, "next"), ("earlier 2016-2018", [2016, 2017, 2018], 2014, [2016, 2017, 2018], "next early")):
    base_w = {y: run(x, y, [], walks, train_from) for y in SIDES}
    new_w = {y: run(x, y, [f"sh_{y}"], walks, train_from) for y in SIDES}
    per = {y: pooled([err(new_w[y], base_w[y], y, seasons)]) for y in SIDES}
    pool = pooled([err(new_w[y], base_w[y], y, seasons) for y in SIDES])
    out(f"  {label}: N1 + column over N1, pooled {N.txt(pool)}; targets {N.txt(per['targets'])}; carries {N.txt(per['carries'])}")
    out(f"      seasons pooled {N.seas(pool[3])}")
    for k, v in (("pooled", pool), *per.items()):
        N.keep(out, f"{tag} {k}", v)
    res[tag] = pool, base_w, new_w

pool, base_w, _ = res["next"]
cop2 = []
for k in range(N.COPIES):
    sh = K.M.shuffle_within(x, ["sh_targets", "sh_carries"], ["season", "pos"], N.SEED + k)
    cop2.append(pooled([err(run(sh, y, [f"sh_{y}"], list(range(2019, 2025)), 2017), base_w[y], y, K.TEST) for y in SIDES])[0])
out(f"  19 copies, 2019-2024: best {N.pct(max(cop2))}, mean {N.pct(np.mean(cop2))}")
out("  planted (2% of the base's squared error), 2019-2024:")
for y in SIDES:
    xt = K.M.shuffle_within(x, [f"sh_{y}"], ["season", "pos"], N.SEED + 999)
    xt = x.join(x.select("gsis_id", "season").with_columns(tw=xt[f"sh_{y}"]), on=["gsis_id", "season"]).with_columns(tw=c("tw") - c("tw").mean().over("pos"))
    mse = float(err(base_w[y], base_w[y], y, K.TEST)[0].mean())
    delta = float(np.sqrt(0.02 * mse) / xt.filter(c("season").is_in(K.TEST))["tw"].std())
    for dl, tag in ((delta, "planted"), (0.0, "nothing planted")):
        xp = xt.with_columns((c(f"y_{y}") + dl * c("tw")).alias("y_p"))
        a = run(xp, y, ["tw"], list(range(2019, 2025)), 2017, truth="y_p")
        b = run(xp, y, [], list(range(2019, 2025)), 2017, truth="y_p")
        out(f"    {y}, {tag}: recovered {N.txt(pooled([err(a, b, y, K.TEST, truth='y_p')]))}")

early = res["next early"][0]
n_pos = sum(v > 0 for v in pool[3].values())
ok_b = pool[0] >= 0.005 and pool[1] > 0 and pool[0] > max(cop2) and n_pos >= 4 and not early[2] < 0
out(f"  VERDICT (b) next season: 2019-2024 {N.txt(pool)}, copies' best {N.pct(max(cop2))}, {n_pos}/6; earlier {N.txt(early)} -> {'PASS' if ok_b else 'does not pass'}")
out(f"Ended {N.now()}")
out.save()
