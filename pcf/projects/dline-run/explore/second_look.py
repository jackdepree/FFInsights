# ruff: noqa: E501
"""dline-run, the second look (2026-12-02/03): method 2, expected yards first, and the roles (H174, I435). Pass rules:
BRIEF.md (committed 18d1709 before this ran). Discovery only, designed runs 2016-2024; the 2025 vault untouched.

Expected run: leave-one-season-out ridge on the situation (down, distance, field, score, 4th quarter), the run's
  cell (side x gap: 7 cells) and the box (participation's defenders_in_box: 5 or fewer, 6, 7, 8 or more; known
  after the season, so this is the between-seasons version; FTN's box, 2022 on, for the in-season check).
The front's yards over expected: its runs' (yards - expected) to date, shrunk to zero by 60 runs.
Where each front player lines up (the CEO's rule): his past run tackles by direction (games before this one, all
  seasons), joined with the depth chart's side; the tackles win from 10 run tackles on. Spots, from the offense's
  view: left edge, inside, right edge. A player is inside if 40% or more of his past tackles were on middle or
  guard-gap runs (or the depth chart says NT/DT/MLB with under 10 tackles).
Roles: run-specialist score = minus the z of rushes a pass among DL, OLB and ILB (roles-archetypes). Between
  seasons: that season's role, on-field from participation; in season: last season's role, on-field from
  participation-live's chances (2019 on). A player without a role gets 0 (the average).
  toward_spec: the run-specialist score of the front players at the spot the run went to (left or right end and
  tackle runs: that side's edge; middle and guard runs: inside), on-field weighted.
  field_spec:  the same over every front player on the field (I435).
Run from pcf/ (PCF_DATA_DIR set):  python projects/dline-run/explore/second_look.py > projects/dline-run/explore/second_look.txt
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl

sys.path.insert(0, "projects/dline-run/explore")
from common import OUTS, c, coef_ci, depth_sides, fmt, gain, lazy, loso_fit, roles_prior, runs, split_half, src, tackle_sides, to_date  # noqa: E402

r = runs()
part = lazy(src.part("play", "participation")).select("game_id", "play_id", box=c("defenders_in_box"))
ftn = lazy(src.part("play", "ftn")).select("game_id", "play_id", fbox=c("n_defense_box"))
r = r.join(part, on=["game_id", "play_id"], how="left").join(ftn, on=["game_id", "play_id"], how="left")
print(f"Runs {r.height:,}; participation's box on {r['box'].is_not_null().mean():.1%}; FTN's box on {r.filter(c('season') >= 2022)['fbox'].is_not_null().mean():.1%} of 2022-2024")
r = r.with_columns(box=c("box").fill_null(c("box").median()).cast(pl.Float64), box_na=c("box").is_null().cast(pl.Float64))
r = r.with_columns(b5=(c("box") <= 5).cast(pl.Float64), b7=(c("box") == 7).cast(pl.Float64), b8=(c("box") >= 8).cast(pl.Float64),
                   dn2=(c("down") == 2).cast(pl.Float64), dn3=(c("down") >= 3).cast(pl.Float64), q4=(c("qtr") >= 4).cast(pl.Float64),
                   *[(c("cell") == k).cast(pl.Float64).alias(f"cl_{k}") for k in ["left_end", "left_tackle", "left_guard", "right_guard", "right_tackle", "right_end"]])
SIT = ["dn2", "dn3", "ydstogo", "yardline_100", "score_differential", "q4"]
CELL = [f"cl_{k}" for k in ["left_end", "left_tackle", "left_guard", "right_guard", "right_tackle", "right_end"]]
BOX = ["b5", "b7", "b8", "box_na"]

print("\n== The expected run (leave-one-season-out)")
for y in ["y", "succ"]:
    yv = r[y].to_numpy()
    for lab, ft in [("situation", SIT), ("+ cell", SIT + CELL), ("+ cell + box", SIT + CELL + BOX)]:
        p = loso_fit(r, ft, y)
        print(f"  {'yards' if y == 'y' else 'success'}, {lab}: explains {1 - np.mean((yv - p) ** 2) / yv.var():.2%}")
    r = r.with_columns(pl.Series(f"x_{y}", loso_fit(r, SIT + CELL + BOX, y)))
b = r.group_by("box").agg(n=pl.len(), y=c("y").mean(), s=c("succ").mean()).sort("box").filter(c("n") > 500)
print("  by the box: " + "; ".join(f"{int(x)}: {yy:.2f} yards, {s:.2f} success ({n:,})" for x, n, yy, s in b.iter_rows()))

print("\n== The front's yards over expected (method 2's rating)")
r = r.with_columns(oe=c("y") - c("x_y"), soe=c("succ") - c("x_succ"))
pg = r.group_by("defteam", "season", "week", "game_id").agg(n=pl.len(), oe=c("oe").mean(), soe=c("soe").mean(), y=c("y").mean())
print("  repeats within a season (stepped up): yards over expected " + f"{split_half(pg, 'defteam', 'oe'):.2f}" + f", success over expected {split_half(pg, 'defteam', 'soe'):.2f}, plain yards {split_half(pg, 'defteam', 'y'):.2f}")
pg = pg.sort("defteam", "season", "week").with_columns(
    d_oe=((c("oe") * c("n")).cum_sum().shift(1, fill_value=0).over("defteam", "season")) / (c("n").cum_sum().shift(1, fill_value=0).over("defteam", "season") + 60),
    d_soe=((c("soe") * c("n")).cum_sum().shift(1, fill_value=0).over("defteam", "season")) / (c("n").cum_sum().shift(1, fill_value=0).over("defteam", "season") + 60))
dA = to_date(r, "defteam", "dA_", by_down=False)
oA = to_date(r, "posteam", "oA_", by_down=False)
dl = pl.read_parquet(OUTS / "dline-play/in_season/e460feda30aa498c99791d5161e335b4/history.parquet").filter(c("quantity") == "front_run_next_game").select("game_id", defteam=c("defteam").replace({"OAK": "LV", "SD": "LAC", "STL": "LA"}), fru=c("mean")).unique(["game_id", "defteam"])
f = r.join(pg.select("game_id", "defteam", "d_oe", "d_soe"), on=["game_id", "defteam"]).join(dA, on=["defteam", "season", "game_id"]).join(oA, on=["posteam", "season", "game_id"]).join(dl, on=["game_id", "defteam"], how="left")
f = f.with_columns(c("fru").fill_nan(None)).drop_nulls(["fru"]).sort("game_id", "play_id")
E = SIT + CELL + BOX
for y in ["y", "succ"]:
    yv = f[y].to_numpy()
    a = (yv - loso_fit(f, E + ["dA_ypc", "oA_ypc", "fru"], y)) ** 2
    bb = (yv - loso_fit(f, E + ["dA_ypc", "oA_ypc", "fru", "d_oe", "d_soe"], y)) ** 2
    print(f"  {'yards' if y == 'y' else 'success'}: over expected beside plain yards a carry and dline-play: " + fmt(gain(a, bb, f["sw"].to_numpy())))

print("\n== Where front players line up: past run tackles against the depth chart")
ts = tackle_sides(r)
ts = ts.with_columns(lean=(c("cLO") + c("cLI") - c("cRO") - c("cRI")) / pl.max_horizontal(c("tn"), pl.lit(1)),  # + = the offense's left
                     inside=(c("cM") + c("cLI") + c("cRI")) / pl.max_horizontal(c("tn"), pl.lit(1)))
ds = depth_sides()
j = ts.join(ds, on=["gsis_id", "game_id"], how="inner").filter(c("tn") >= 10)
print(f"  player-games with a depth-chart spot and 10+ past run tackles: {j.height:,}; with a listed side: {j['dside'].is_not_null().sum():,} (the depth charts from 2016 rarely list one)")
print(f"  inside or edge: listed inside (DT, NT, ILB, MLB): {j.filter(c('dinside') == 1)['inside'].mean():.2f} of past tackles inside; listed edge (DE, OLB, EDGE): {j.filter(c('dinside') == 0)['inside'].mean():.2f}")
ag = ((j['inside'] >= 0.4).cast(pl.Float64) == j['dinside']).mean()
print(f"  agreement on inside or edge (40% or more of past tackles inside = inside): {ag:.1%}")
js = j.drop_nulls("dside")
if js.height:
    print(f"  agreement on the side where listed: {((js['lean'] > 0) == (js['dside'] > 0)).mean():.1%} of {js.height:,}")
e = j.filter(c("dinside") == 0)
print(f"  edge players' lean to one side: mean |lean| {e['lean'].abs().mean():.2f}; leaning 0.2 or more one way: {(e['lean'].abs() >= 0.2).mean():.1%}")
# does a player's side repeat from season to season? (players with 10+ run tackles in both seasons)
K5 = ["cLO", "cLI", "cM", "cRI", "cRO"]
lp = ts.sort("gsis_id", "season", "week").group_by("gsis_id", "season").agg(*[c(k).last() for k in K5]).sort("gsis_id", "season")
lp = lp.with_columns(*[(c(k) - c(k).shift(1, fill_value=0).over("gsis_id")).alias("s" + k) for k in K5])  # counts within the season (to its last game)
lp = lp.with_columns(sn=pl.sum_horizontal(*["s" + k for k in K5])).with_columns(sl=(c("scLO") + c("scLI") - c("scRO") - c("scRI")) / c("sn"))
lp = lp.with_columns(nl=c("sl").shift(-1).over("gsis_id"), nn=c("sn").shift(-1).over("gsis_id"), ns=c("season").shift(-1).over("gsis_id")).filter((c("sn") >= 10) & (c("nn") >= 10) & (c("ns") == c("season") + 1))
print(f"  a player's lean, one season against the next ({lp.height:,} pairs): correlation {np.corrcoef(lp['sl'].to_numpy(), lp['nl'].to_numpy())[0, 1]:.2f}")

# each front player's spot, per game: the depth chart says inside or edge; the tackles give the side (and inside
# when the depth chart has no spot)
spot = ts.join(ds.select("gsis_id", "game_id", "dinside", "dside"), on=["gsis_id", "game_id"], how="left")
spot = spot.with_columns(ins=pl.when(c("dinside").is_not_null()).then(c("dinside") == 1).when(c("tn") >= 10).then(c("inside") >= 0.4).otherwise(None))
spot = spot.with_columns(sp=pl.when(c("ins")).then(pl.lit("in")).when(c("ins").not_()).then(
    pl.when(c("dside") == 1).then(pl.lit("L")).when(c("dside") == -1).then(pl.lit("R")).when((c("tn") >= 10) & (c("lean") > 0)).then(pl.lit("L")).when((c("tn") >= 10) & (c("lean") < 0)).then(pl.lit("R")).otherwise(None)).otherwise(None))
spot = spot.select("gsis_id", "game_id", "sp").drop_nulls("sp").unique(["gsis_id", "game_id"])
print("  spots (player-games): " + ", ".join(f"{k} {v:,}" for k, v in spot.group_by("sp").len().sort("sp").iter_rows()))

rp = roles_prior()  # season + 1 (in-season use)
rs = rp.with_columns(season=c("season") - 1)  # the same season (between seasons)
r = r.with_columns(toward=pl.when(c("run_location") == "left").then(pl.when(c("run_gap") == "guard").then(pl.lit("in")).otherwise(pl.lit("L"))).when(c("run_location") == "right").then(pl.when(c("run_gap") == "guard").then(pl.lit("in")).otherwise(pl.lit("R"))).otherwise(pl.lit("in")))


def role_frame(onf: pl.DataFrame, roles: pl.DataFrame, label: str) -> pl.DataFrame:
    """onf: game_id, play_id, gsis_id, p (on-field chance). Returns per run: field_spec, toward_spec, away_spec."""
    x = onf.join(r.select("game_id", "play_id", "season", "toward"), on=["game_id", "play_id"]).join(roles, on=["gsis_id", "season"], how="inner")
    x = x.join(spot, on=["gsis_id", "game_id"], how="left")  # no spot: counted on the field, at no spot
    away = pl.when(c("toward") == "L").then(pl.lit("R")).when(c("toward") == "R").then(pl.lit("L")).otherwise(pl.lit("none"))
    agg = x.group_by("game_id", "play_id").agg(
        field_spec=(c("spec") * c("p")).sum() / c("p").sum(),
        toward_spec=(c("spec") * c("p")).filter(c("sp") == c("toward")).sum() / c("p").filter(c("sp") == c("toward")).sum(),
        away_spec=(c("spec") * c("p")).filter(c("sp") == away).sum() / c("p").filter(c("sp") == away).sum(),
        toward_run=(c("is_run") * c("p")).filter(c("sp") == c("toward")).sum() - (c("is_rush") * c("p")).filter(c("sp") == c("toward")).sum(),
        n_spot=c("p").filter(c("sp") == c("toward")).sum(),
        field_run=((c("is_run") - c("is_rush")) * c("p")).sum() / c("p").sum(),
        n_front=c("p").sum())
    agg = agg.with_columns(*[c(k).fill_nan(None) for k in ["field_spec", "toward_spec", "away_spec"]])
    print(f"  {label}: runs with a front on the field {agg.height:,}; with a player at the run's spot {agg['toward_spec'].is_not_null().sum():,}; mean front players with a role {agg['n_front'].mean():.1f}")
    return agg


print("\n== H174 and I435: the roles")
onf = lazy(src.part("player_play", "on_field")).filter((c("side") == "defense") & c("season").is_between(2016, 2024)).select("game_id", "play_id", "gsis_id", p=pl.lit(1.0))
onf = onf.join(r.select("game_id", "play_id"), on=["game_id", "play_id"])
retro = role_frame(onf, rs, "between seasons (participation, that season's roles)")
live = pl.scan_parquet(str(OUTS / "participation-live/6f13a56965644245a9c06384f0959448/history.parquet")).filter((c("side") == "defense") & (c("quantity") == "on_field_chance")).select("game_id", "play_id", "gsis_id", p=c("mean")).collect()
live = live.join(r.select("game_id", "play_id"), on=["game_id", "play_id"])
inseason = role_frame(live, rp, "in season (participation-live's chances, last season's roles)")

for lab, rf in [("between seasons, 2016-2024", retro), ("in season, 2019-2024", inseason)]:
    g = r.join(rf, on=["game_id", "play_id"]).drop_nulls(["field_spec", "toward_spec"]).sort("game_id", "play_id")
    g = g.with_columns(away_spec=c("away_spec").fill_null(c("field_spec")), x_y=c("x_y"), x_succ=c("x_succ"))
    print(f"\n  -- {lab}: {g.height:,} runs")
    for y in ["succ", "y"]:
        ft = E + ["field_spec", "toward_spec"]
        b1, lo1, hi1 = coef_ci(g, ft, y, "toward_spec")
        b2, lo2, hi2 = coef_ci(g, E + ["field_spec"], y, "field_spec")
        u = "points of success" if y == "succ" else "yards"
        k = 100 if y == "succ" else 1
        print(f"  {u} per sd: toward_spec {k * b1:+.2f} (90% {k * lo1:+.2f} to {k * hi1:+.2f}) beside field_spec; field_spec alone (I435) {k * b2:+.2f} (90% {k * lo2:+.2f} to {k * hi2:+.2f})")
        if y == "succ":
            for s0, s1 in [(2016, 2019), (2020, 2024)]:
                gg = g.filter(c("season").is_between(s0, s1))
                if gg.height > 1000:
                    bb, lo, hi = coef_ci(gg, ft, y, "toward_spec")
                    print(f"    {s0}-{s1}: toward_spec {100 * bb:+.2f} (90% {100 * lo:+.2f} to {100 * hi:+.2f})")
            edges = g.filter(c("toward") != "in")
            bb, lo, hi = coef_ci(edges, ft + ["away_spec"], y, "toward_spec")
            ba, la, ha = coef_ci(edges, ft + ["away_spec"], y, "away_spec")
            print(f"    edge runs only ({edges.height:,}): toward {100 * bb:+.2f} (90% {100 * lo:+.2f} to {100 * hi:+.2f}); the far edge {100 * ba:+.2f} (90% {100 * la:+.2f} to {100 * ha:+.2f})")
            bl, ll, hl = coef_ci(g, E + ["field_spec", "toward_run"], y, "toward_run")
            print(f"    by the labels (run defenders less pass rushers at the spot): {100 * bl:+.2f} (90% {100 * ll:+.2f} to {100 * hl:+.2f})")
        yv = g[y].to_numpy()
        sw = g["sw"].to_numpy()
        a = (yv - loso_fit(g, E, y)) ** 2
        b_ = (yv - loso_fit(g, E + ["field_spec"], y)) ** 2
        c_ = (yv - loso_fit(g, E + ["field_spec", "toward_spec"], y)) ** 2
        print(f"    pays ({u}): field_spec beside the expected run {fmt(gain(a, b_, sw))}; toward_spec beside both {fmt(gain(b_, c_, sw))}")

print("\n== A check added after the results above (stated): the labels as a share, with the count at the spot held apart")
for lab, rf in [("between seasons, 2016-2024", retro), ("in season, 2019-2024", inseason)]:
    g = r.join(rf, on=["game_id", "play_id"]).filter(c("n_spot") > 0.5).with_columns(share=c("toward_run") / c("n_spot")).sort("game_id", "play_id")
    ft = E + ["field_run", "n_spot", "share"]
    out = []
    for s0, s1 in [(2016, 2024), (2016, 2019), (2020, 2024)]:
        gg = g.filter(c("season").is_between(s0, s1))
        if gg.height > 1000:
            b_, lo, hi = coef_ci(gg, ft, "succ", "share")
            out.append(f"{s0}-{s1} {100 * b_:+.2f} ({100 * lo:+.2f} to {100 * hi:+.2f})")
    bn, ln_, hn = coef_ci(g, ft, "succ", "n_spot")
    bf, lf, hf = coef_ci(g, ft, "succ", "field_run")
    print(f"  {lab} ({g.height:,} runs), points of success per sd: the run-defender share at the spot " + "; ".join(out))
    print(f"    held apart: players at the spot {100 * bn:+.2f} ({100 * ln_:+.2f} to {100 * hn:+.2f}); the field's run-defender share {100 * bf:+.2f} ({100 * lf:+.2f} to {100 * hf:+.2f})")
    yv, sw = g["succ"].to_numpy(), g["sw"].to_numpy()
    a = (yv - loso_fit(g, E + ["field_run", "n_spot"], "succ")) ** 2
    b2 = (yv - loso_fit(g, ft, "succ")) ** 2
    print(f"    pays: the share beside the expected run, the field's share and the count: {fmt(gain(a, b2, sw))}")
