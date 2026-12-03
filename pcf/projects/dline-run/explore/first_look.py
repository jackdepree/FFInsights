# ruff: noqa: E501
"""dline-run, the first look (2026-12-02): the noise ceiling and method 1, the ladder (H172, I434, H173). Pass
rules: BRIEF.md (committed 18d1709 before this ran). Discovery only, designed runs 2016-2024; the 2025 vault untouched.

Every rate is season to date, before the run's game, shrunk to the league (common.K). Per run, the forecasts are
leave-one-season-out ridge on standardized inputs; gains are the % fall in squared error, with 90% intervals from
resampled season-weeks.
  situation: down (dummies), yards to go, field position, score margin, 4th quarter.
  base:      situation + the defense's and the offense's plain yards a carry to date + dline-play's run rating
             (front_run_next_game, its pinned walk-forward history).
  H172:      base + the defense's four measures in the run's down (yards a carry, yards less to go, 20-yard rate,
             spread of yards).
  I434:      situation + both sides' four measures in the run's down, against situation + both sides' plain yards a carry.
  H173:      I434's model + each defense measure x the same offense measure, and the defense's yards a carry in the
             down x line-play's run rating (2021-2024), against I434's model.
Run from pcf/ (PCF_DATA_DIR set):  python projects/dline-run/explore/first_look.py > projects/dline-run/explore/first_look.txt
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl

sys.path.insert(0, "projects/dline-run/explore")
from common import OUTS, c, coef_ci, fmt, gain, loso_fit, runs, split_half, to_date  # noqa: E402

r = runs()
print(f"Designed runs 2016-2024: {r.height:,}; a defense faces {r.group_by('defteam', 'season').len()['len'].mean():.0f} a season")
print("  by down: " + ", ".join(f"{d} {r.filter(c('down') == d).group_by('defteam', 'season').len()['len'].mean():.0f}" for d in (1, 2, 3, 4)))

print("\n== The noise ceiling")
sd_y = r["y"].std()
print(f"  a run's yards: mean {r['y'].mean():.2f}, sd {sd_y:.2f}; success {r['succ'].mean():.3f}; 20+ yards {r['r20'].mean():.4f}")
tg = r.group_by("defteam", "season", "week", "game_id", "down").agg(n=pl.len(), ypc=c("y").mean(), gap=c("gap").mean(), r20=c("r20").mean(), var=c("y").var(), succ=c("succ").mean())
tga = r.group_by("defteam", "season", "week", "game_id").agg(n=pl.len(), ypc=c("y").mean(), gap=c("gap").mean(), r20=c("r20").mean(), var=c("y").var(), succ=c("succ").mean(), stuff=(c("y") <= 0).cast(pl.Float64).mean())
print("  how much each defense measure repeats within a season (odd against even games, stepped up to a season):")
print("    all downs:   " + ", ".join(f"{m} {split_half(tga.drop_nulls(m), 'defteam', m):.2f}" for m in ["stuff", "succ", "ypc", "gap", "r20", "var"]))
for d in (1, 2, 3):
    x = tg.filter(c("down") == d)
    print(f"    down {d}:      " + ", ".join(f"{m} {split_half(x.drop_nulls(m), 'defteam', m):.2f}" for m in ["succ", "ypc", "gap", "r20", "var"]))
oga = r.group_by("posteam", "season", "week", "game_id").agg(n=pl.len(), ypc=c("y").mean(), succ=c("succ").mean())
print("    the offense, all downs: " + ", ".join(f"{m} {split_half(oga, 'posteam', m):.2f}" for m in ["succ", "ypc"]))

# per-run frame
dA = to_date(r, "defteam", "dA_", by_down=False)
oA = to_date(r, "posteam", "oA_", by_down=False)
dD = to_date(r, "defteam", "d_")
oD = to_date(r, "posteam", "o_")
dl = pl.read_parquet(OUTS / "dline-play/in_season/e460feda30aa498c99791d5161e335b4/history.parquet").filter(c("quantity") == "front_run_next_game").select("game_id", defteam=c("defteam").replace({"OAK": "LV", "SD": "LAC", "STL": "LA"}), fru=c("mean")).unique(["game_id", "defteam"])
ln = pl.read_parquet(OUTS / "line-play/in_season/bfc3af4e70a144eeb4364f4c3dcb7414/history.parquet").filter(c("quantity") == "line_run_next_game").select("game_id", posteam=c("team").replace({"OAK": "LV", "SD": "LAC", "STL": "LA"}), lr=c("mean")).unique(["game_id", "posteam"])
f = r.join(dA, on=["defteam", "season", "game_id"]).join(oA, on=["posteam", "season", "game_id"]).join(dD, on=["defteam", "season", "down", "game_id"]).join(oD, on=["posteam", "season", "down", "game_id"]).join(dl, on=["game_id", "defteam"], how="left")
f = f.with_columns(dn2=(c("down") == 2).cast(pl.Float64), dn3=(c("down") >= 3).cast(pl.Float64), q4=(c("qtr") >= 4).cast(pl.Float64)).with_columns(c("fru").fill_nan(None)).drop_nulls(["fru"]).sort("game_id", "play_id")
print(f"\n  per-run frame: {f.height:,} runs with every input (dline-play's rating joins {f.height / r.height:.1%})")
SIT = ["dn2", "dn3", "ydstogo", "yardline_100", "score_differential", "q4"]
MEAS = ["ypc", "gap", "r20", "var"]
sw = f["sw"].to_numpy()


def score(feats_a, feats_b, label, df=f, ys=("y", "succ")):
    out = []
    for y in ys:
        yv = df[y].to_numpy()
        a = (yv - loso_fit(df, feats_a, y)) ** 2
        b = (yv - loso_fit(df, feats_b, y)) ** 2
        out.append(f"{'yards' if y == 'y' else 'success'} {fmt(gain(a, b, df['sw'].to_numpy()))}")
    print(f"  {label}: " + "; ".join(out))


print("\n== How much of a run the situation and the plain rates explain (leave-one-season-out)")
for y in ["y", "succ"]:
    yv = f[y].to_numpy()
    for lab, ft in [("situation", SIT), ("+ both plain yards a carry + dline-play", SIT + ["dA_ypc", "oA_ypc", "fru"])]:
        p = loso_fit(f, ft, y)
        print(f"  {'yards' if y == 'y' else 'success'}, {lab}: explains {1 - np.mean((yv - p) ** 2) / yv.var():.2%}")

BASE = SIT + ["dA_ypc", "oA_ypc", "fru"]
print("\n== H172: the defense's measures in the run's down, beside the base")
score(BASE, BASE + [f"d_{m}" for m in MEAS], "all four")
for m in MEAS:
    score(BASE, BASE + [f"d_{m}"], f"d_{m} alone")
score(BASE, BASE + [f"dA_{m}" for m in ["gap", "r20", "var"]], "the same measures over all downs (not by down)")
for m in MEAS:
    b, lo, hi = coef_ci(f, BASE + [f"d_{x}" for x in MEAS], "y", f"d_{m}")
    print(f"    yards per sd of d_{m}: {b:+.3f} (90% {lo:+.3f} to {hi:+.3f})")

print("\n== I434: both sides' down measures, added, against both sides' plain yards a carry")
P0 = SIT + ["dA_ypc", "oA_ypc"]
P1 = SIT + [f"d_{m}" for m in MEAS] + [f"o_{m}" for m in MEAS]
score(P0, P1, "replacing")
score(P0, P0 + [f"d_{m}" for m in MEAS] + [f"o_{m}" for m in MEAS], "added to the plain rates")

print("\n== H173: front x offense interactions in the down")
fi = f.with_columns(*[(((c(f"d_{m}") - c(f"d_{m}").mean()) / c(f"d_{m}").std()) * ((c(f"o_{m}") - c(f"o_{m}").mean()) / c(f"o_{m}").std())).alias(f"x_{m}") for m in MEAS])
score(P1, P1 + [f"x_{m}" for m in MEAS], "the four products, 2016-2024", df=fi)
for m in MEAS:
    b, lo, hi = coef_ci(fi, P1 + [f"x_{x}" for x in MEAS], "y", f"x_{m}")
    print(f"    yards per sd of x_{m}: {b:+.3f} (90% {lo:+.3f} to {hi:+.3f})")
fl = fi.join(ln, on=["game_id", "posteam"]).drop_nulls("lr").with_columns(xl=((c("d_ypc") - c("d_ypc").mean()) / c("d_ypc").std()) * ((c("lr") - c("lr").mean()) / c("lr").std()))
score(P1 + ["lr"], P1 + ["lr", "xl"], f"the defense's down yards x line-play's run rating, {fl['season'].min()}-{fl['season'].max()} ({fl.height:,} runs)", df=fl)
b, lo, hi = coef_ci(fl, P1 + ["lr", "xl"], "y", "xl")
print(f"    yards per sd x sd: {b:+.3f} (90% {lo:+.3f} to {hi:+.3f})")

print("\n== Pays at the game (H172): the front's run EPA allowed a run, team-games")
gm = f.group_by("game_id", "defteam", "season", "sw").agg(epa=c("epa").mean(), n=pl.len(), *[c(x).first() for x in ["dA_ypc", "dA_gap", "dA_r20", "dA_var", "fru"]]).sort("game_id", "defteam")
yv = gm["epa"].to_numpy()
a = (yv - loso_fit(gm, ["dA_ypc", "fru"], "epa")) ** 2
b = (yv - loso_fit(gm, ["dA_ypc", "fru", "dA_gap", "dA_r20", "dA_var"], "epa")) ** 2
print(f"  {gm.height:,} team-games; the measures beside plain yards a carry and dline-play: " + fmt(gain(a, b, gm["sw"].to_numpy())))
a0 = (yv - loso_fit(gm, ["dA_ypc"], "epa")) ** 2
print("  dline-play's run rating beside plain yards a carry: " + fmt(gain(a0, a, gm["sw"].to_numpy())))
