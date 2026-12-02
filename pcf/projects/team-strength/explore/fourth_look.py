# ruff: noqa: E501
"""team-strength, the fourth look (2026-12-02): the other two horizons (the rest of the season; next season's wins),
top-down against bottom-up and both, and bottom-up reached back to 2020 without line-play's run rating (which
starts in 2021). A report, not a hunch's test (BRIEF.md, pass rules). Discovery only; the 2025 vault untouched.

Rest of the season, at a team's 6th and 10th game: the mean margin of its remaining games.
  top-down:  Elo's team rating then, team-efficiency's offense and defense ratings then;
  bottom-up: qb-talent's rest-of-season value, line-play's rest-of-season pass and run ratings, dline-play's
             rest-of-season run rating and next-game pass rating (the front's);
  every model also gets the remaining opponents' mean Elo rating (the schedule is known).
Next season's win share (wins + half the ties, over games):
  top-down:  the team's last Elo rating, its last offense and defense ratings, its points margin a game;
  bottom-up: qb-talent's next-season EPA a dropback for the week-1 starter (known at kickoff of week 1; a QB with
             no history gets the 10th percentile), line-play's next-season pass and run ratings, dline-play's
             next-season run rating and this season's pass rating (the front's).
Fits are ridge, leave-one-season-out; intervals resample team-seasons (2,000 draws).

Run from pcf/ (PCF_DATA_DIR set):  python projects/team-strength/explore/fourth_look.py > projects/team-strength/explore/fourth_look.txt
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl

sys.path.insert(0, "projects/team-strength/explore")
from common import OUTS, bottom_up_features, c, fmt, gain, games, hist, loso, top_down_features  # noqa: E402

g = games(2016, 2024)
elo = hist("elo").filter(c("quantity") == "home_margin").select("game_id", "home_rating", "away_rating")
eff = hist("eff").select("game_id", "team", "off_rating", "def_rating").unique(["game_id", "team"])
qbv = hist("qbv").filter(c("quantity") == "value_points_rest_of_season").select("game_id", "team", qb_rest=c("mean")).unique(["game_id", "team"])
ln = hist("line").pivot(on="quantity", index=["game_id", "team"], values="mean", aggregate_function="first").select("game_id", "team", lp_rest=c("line_pass_rest_of_season"), lr_rest=c("line_run_rest_of_season"))
dl = hist("dline").pivot(on="quantity", index=["game_id", "team", "defteam"], values="mean", aggregate_function="first").select("game_id", team=c("defteam"), fr_rest=c("front_run_rest_of_season"), fp=c("front_pass_next_game"))
gx = g.join(elo, on="game_id")
tg = pl.concat([gx.select("game_id", "season", "week", team=c("home_team"), opp=c("away_team"), m=c("margin"), rating=c("home_rating"), opp_rating=c("away_rating")),
                gx.select("game_id", "season", "week", team=c("away_team"), opp=c("home_team"), m=-c("margin"), rating=c("away_rating"), opp_rating=c("home_rating"))]).sort("team", "season", "week")
tg = tg.with_columns(gno=pl.int_range(pl.len()).over("team", "season") + 1).join(eff, on=["game_id", "team"], how="left").join(qbv, on=["game_id", "team"], how="left").join(ln, on=["game_id", "team"], how="left").join(dl, on=["game_id", "team"], how="left")

print("== The rest of the season (mean margin of the remaining games)")
for at in (6, 10):
    rest = tg.filter(c("gno") >= at).group_by("team", "season").agg(actual=c("m").mean(), opp_r=c("opp_rating").mean())
    now = tg.filter(c("gno") == at)
    d = now.join(rest, on=["team", "season"]).sort("team", "season")
    TD = ["rating", "off_rating", "def_rating", "opp_r"]
    BU = ["qb_rest", "lp_rest", "lr_rest", "fr_rest", "fp", "opp_r"]
    full = d.drop_nulls(TD)
    p_td_all = loso(full, TD, y="actual")
    print(f"  at game {at}: top-down 2016-2024, {full.height} team-seasons; misses by {np.sqrt(np.mean((full['actual'].to_numpy() - p_td_all) ** 2)):.2f} points a game")
    b = d.drop_nulls(TD + BU)
    y = b["actual"].to_numpy()
    se = {k: (y - loso(b, f, y="actual")) ** 2 for k, f in [("TD", TD), ("BU", BU), ("BOTH", TD + [x for x in BU if x != "opp_r"])]}
    ids = np.arange(len(y))
    print(f"    the seasons every part covers ({b['season'].min()}-{b['season'].max()}, {b.height} team-seasons): TD misses by {np.sqrt(se['TD'].mean()):.2f}")
    print("    bottom-up against top-down: " + fmt(gain(se["TD"], se["BU"], ids)) + "; both against top-down: " + fmt(gain(se["TD"], se["BOTH"], ids)))

print("\n== Next season's win share")
res = pl.concat([g.select("season", "week", team=c("home_team"), m=c("margin")), g.select("season", "week", team=c("away_team"), m=-c("margin"))])
ws = res.group_by("team", "season").agg(win=((c("m") > 0).cast(pl.Float64) + 0.5 * (c("m") == 0).cast(pl.Float64)).mean(), pm=c("m").mean())
lastg = tg.sort("week").group_by("team", "season").agg(c("rating").last(), c("off_rating").last(), c("def_rating").last())
ts = ws.join(lastg, on=["team", "season"]).with_columns(nxt=c("season") + 1)
ts = ts.join(ws.select("team", season=c("season"), win_next=c("win")), left_on=["team", "nxt"], right_on=["team", "season"])
BS = {"line": "line-play/between_seasons/bfc3af4e70a144eeb4364f4c3dcb7414", "dline": "dline-play/between_seasons/e460feda30aa498c99791d5161e335b4", "qb": "qb-talent/next_season/cfa68589a8f64f238f565524d81c34f5"}
lb = pl.read_parquet(OUTS / BS["line"] / "history.parquet").pivot(on="quantity", index=["team", "season"], values="mean", aggregate_function="first")
db = pl.read_parquet(OUTS / BS["dline"] / "history.parquet").pivot(on="quantity", index=["team", "season"], values="mean", aggregate_function="first")
qn = pl.read_parquet(OUTS / BS["qb"] / "history.parquet").select("gsis_id", "season", qbn=c("mean")).unique(["gsis_id", "season"])
w1 = games(2017, 2024).sort("week")
w1 = pl.concat([w1.select("season", "week", team=c("home_team"), qb=c("home_qb_id")), w1.select("season", "week", team=c("away_team"), qb=c("away_qb_id"))]).sort("week").group_by("team", "season").agg(c("qb").first())
w1 = w1.join(qn, left_on=["qb", "season"], right_on=["gsis_id", "season"], how="left")
q10 = w1["qbn"].drop_nulls().quantile(0.1)
w1 = w1.with_columns(qb_missing=c("qbn").is_null().cast(pl.Float64), qbn=c("qbn").fill_null(q10))
ts = ts.join(w1.select("team", nxt=c("season"), qbn="qbn", qb_missing="qb_missing"), on=["team", "nxt"], how="left")
ts = ts.join(lb.select("team", nxt=c("season"), lpn=c("line_pass_next_season"), lrn=c("line_run_next_season")), on=["team", "nxt"], how="left")
ts = ts.join(db.select("team", nxt=c("season"), frn=c("front_run_next_season")), on=["team", "nxt"], how="left").join(db.select("team", "season", fps=c("front_pass_season")), on=["team", "season"], how="left")
TD = ["rating", "off_rating", "def_rating", "pm"]
for label, BU in [("with line-play's run rating", ["qbn", "qb_missing", "lpn", "lrn", "frn", "fps"]), ("without it (reaching back further)", ["qbn", "qb_missing", "lpn", "frn", "fps"])]:
    b = ts.drop_nulls(TD + BU).sort("team", "season")
    y = b["win_next"].to_numpy()
    se = {k: (y - loso(b, f, y="win_next")) ** 2 for k, f in [("TD", TD), ("BU", BU), ("BOTH", TD + BU)]}
    se["flat"] = (y - 0.5) ** 2
    ids = np.arange(len(y))
    print(f"  {label}: next seasons {b['nxt'].min()}-{b['nxt'].max()}, {b.height} team-seasons; misses (win share): flat {np.sqrt(se['flat'].mean()):.3f}, TD {np.sqrt(se['TD'].mean()):.3f}, BU {np.sqrt(se['BU'].mean()):.3f}, both {np.sqrt(se['BOTH'].mean()):.3f}")
    print("    top-down against a flat .500: " + fmt(gain(se["flat"], se["TD"], ids)) + "; bottom-up against top-down: " + fmt(gain(se["TD"], se["BU"], ids)) + "; both against top-down: " + fmt(gain(se["TD"], se["BOTH"], ids)))

print("\n== Next game's margin, bottom-up without line-play's run rating (2020-2024; matchup pressure starts 2020)")
td, tdf = top_down_features(g)
bu, buf = bottom_up_features(td)
buf2 = [f for f in buf if not f.endswith("_lr")]
b = bu.filter(c("season") >= 2020).drop_nulls(buf2 + tdf).sort("game_id")
y, sw = b["margin"].to_numpy(), b["sw"].to_numpy()
se = {k: (y - loso(b, f)) ** 2 for k, f in [("TD", tdf), ("BU", buf2), ("BOTH", tdf + buf2)]}
se["MKT"] = (y - b["spread_line"].to_numpy()) ** 2
print(f"  games: {b.height}; against the market: TD {fmt(gain(se['MKT'], se['TD'], sw))}, BU {fmt(gain(se['MKT'], se['BU'], sw))}, both {fmt(gain(se['MKT'], se['BOTH'], sw))}")
print("  both against top-down: " + fmt(gain(se["TD"], se["BOTH"], sw)) + "; both against bottom-up: " + fmt(gain(se["BU"], se["BOTH"], sw)))
