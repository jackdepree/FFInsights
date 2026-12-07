# ruff: noqa: E501
"""team-strength, the seventh look (2026-12-07, the reopened round): I459, H189, H190, and next season's wins.
Pass rules: BRIEF.md, "Pass rules for the reopened round" (committed a01bbf9 before this ran). Discovery only,
regular seasons; the 2025 vault untouched.

The frame: next game's home margin. Walk-forward (W27): each test season 2019-2024 is fit on earlier seasons only.
Bottom-up's parts start 2018 (line-play), so its fits train from 2018; top-down's from 2016. Ridge (standardized,
alpha chosen inside the training seasons). Intervals: 90%, resampled season-weeks.
  - I459: bottom-up plus VOE's job sums (the shipped jobs: qb, back, receiver; rush, run_d) against bottom-up alone.
  - H189: that same bottom-up-with-VOE against top-down (Elo plus team-efficiency's four units).
  - H190: drop-one gains of offense's VOE sums and defense's, and the difference's interval (defense less offense).
Reported, not pass rules: VOE alone; every job (adding coverage and line); VOE beside top-down; beside the market;
next season's win total.

Run from projects/team-strength/explore (PCF_DATA_DIR set):  python seventh_look.py > seventh_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl
from common import (
    SEED,
    TESTS,
    B,
    beside_market,
    bottom_up_features,
    c,
    fmt,
    gain,
    games,
    hist,
    top_down_features,
    wf,
)
from voe_game import job_sums, to_game

SHIP = ["v_qb", "v_back", "v_receiver", "v_rush", "v_run_d"]  # VOE's columns carry v_ (qb-talent's own is qb)
OFFJ, DEFJ = ["v_qb", "v_back", "v_receiver"], ["v_rush", "v_run_d"]


def diff_gain(se_full, se_a, se_b, clusters, seed=SEED):
    """(gain of a) - (gain of b), where gain_x = 1 - SE(full)/SE(full less x); 90% interval from resampled clusters."""
    u, inv = np.unique(clusters, return_inverse=True)
    f, a, b = (np.bincount(inv, v) for v in (se_full, se_a, se_b))
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=B)
    d = (1 - (w @ f) / (w @ a)) - (1 - (w @ f) / (w @ b))
    est = (1 - f.sum() / a.sum()) - (1 - f.sum() / b.sum())
    return 100 * est, 100 * np.quantile(d, 0.05), 100 * np.quantile(d, 0.95)


g = games(2016, 2024)
bu, buf = bottom_up_features(g)
td, tdf = top_down_features(g)
vs = job_sums(prefix="v_")
ALLJ = [f"v_{k}" for k in ["qb", "back", "receiver", "line", "rush", "cover", "run_d"]]
bu, vf_all = to_game(bu, vs, ALLJ)
vf = [f"{s}_{k}" for s in "ha" for k in SHIP]
vo = [f"{s}_{k}" for s in "ha" for k in OFFJ]
vd = [f"{s}_{k}" for s in "ha" for k in DEFJ]
# one frame: games with every part (bottom-up from 2018), top-down joined on
d = bu.join(td.select("game_id", *tdf), on="game_id", how="inner").filter(c("season").is_in(TESTS) | (c("season") == 2018)).sort("game_id")
te = d["season"].is_in(TESTS).to_numpy()
y = d["margin"].to_numpy()
sw = d["sw"].to_numpy()[te]
print(f"Games with every part: {d.height:,} (tests 2019-2024: {te.sum():,}); bottom-up from 2018, top-down from 2016")
print("VOE's job sums on a team-game (shipped jobs), mean and sd: " + ", ".join(f"{k} {vs[k].mean():+.3f} ({vs[k].std():.3f})" for k in SHIP))

# top-down trains from 2016: fit it on its own frame, then carry the predictions to d's games
tdf_full = td.filter(c("season") <= 2024).sort("game_id")
tdp = pl.DataFrame({"game_id": tdf_full["game_id"], "p_td": wf(tdf_full, tdf, first_train=2016)})
d = d.join(tdp, on="game_id", how="left").sort("game_id")
# line-play's run rating is missing 2018-2020 and the matchup pressure 2018-2019 (whole seasons): filled at the
# league's mean (a team-game with no reading is treated as average). The strict check, every part read, is below.
d = d.with_columns([c(f).fill_null(c(f).mean()) for f in buf])
pred = {
    "top-down (Elo + units)": d["p_td"].to_numpy(),
    "Elo alone": wf(d.join(td.select("game_id"), on="game_id"), ["elo"], first_train=2018),
    "bottom-up": wf(d, buf, first_train=2018),
    "bottom-up + VOE (shipped)": wf(d, buf + vf, first_train=2018),
    "bottom-up + VOE (all jobs)": wf(d, buf + vf_all, first_train=2018),
    "VOE alone (shipped)": wf(d, vf, first_train=2018),
    "bottom-up + VOE less offense's": wf(d, buf + vd, first_train=2018),
    "bottom-up + VOE less defense's": wf(d, buf + vo, first_train=2018),
    "top-down + VOE (shipped)": wf(d, tdf + vf, first_train=2018),
    "top-down (from 2018)": wf(d, tdf, first_train=2018),
}
se = {k: (y - v)[te] ** 2 for k, v in pred.items()}
print("\n== Each forecast's miss, 2019-2024 (root mean squared error, points)")
for k, v in se.items():
    print(f"  {k:32}: {np.sqrt(v.mean()):.3f}")

print("\n== I459: bottom-up plus VOE's job sums against bottom-up alone (holds if the interval clears zero)")
print("  shipped jobs: " + fmt(gain(se["bottom-up"], se["bottom-up + VOE (shipped)"], sw)))
print("  every job (reported): " + fmt(gain(se["bottom-up"], se["bottom-up + VOE (all jobs)"], sw)))
ss = d["season"].to_numpy()[te]
print("  by season: " + ", ".join(f"{s} {100 * (1 - se['bottom-up + VOE (shipped)'][ss == s].sum() / se['bottom-up'][ss == s].sum()):+.2f}%" for s in TESTS))

print("\n== H189: bottom-up with VOE against top-down (holds if the interval clears zero)")
print("  against top-down (trained from 2016): " + fmt(gain(se["top-down (Elo + units)"], se["bottom-up + VOE (shipped)"], sw)))
print("  against top-down trained from 2018 too (same training span, reported): " + fmt(gain(se["top-down (from 2018)"], se["bottom-up + VOE (shipped)"], sw)))
print("  bottom-up alone against top-down (the first round's gap, walk-forward): " + fmt(gain(se["top-down (Elo + units)"], se["bottom-up"], sw)))
print("  against Elo alone: " + fmt(gain(se["Elo alone"], se["bottom-up + VOE (shipped)"], sw)))
print("  by season: " + ", ".join(f"{s} {100 * (1 - se['bottom-up + VOE (shipped)'][ss == s].sum() / se['top-down (Elo + units)'][ss == s].sum()):+.2f}%" for s in TESTS))
print("  reported: VOE beside top-down: " + fmt(gain(se["top-down (from 2018)"], se["top-down + VOE (shipped)"], sw)))

print("\n== The strict check (reported): seasons where every bottom-up part is read, tests 2022-2024 fit from 2021")
st = d.filter(c("season") >= 2021)
t3 = st["season"].is_in([2022, 2023, 2024]).to_numpy()
y3, sw3 = st["margin"].to_numpy(), st["sw"].to_numpy()[t3]
s3 = {k: (y3 - wf(st, f, first_train=2021, tests=[2022, 2023, 2024]))[t3] ** 2 for k, f in {"bu": buf, "bu+voe": buf + vf, "td": tdf}.items()}
s3["td16"] = (y3 - st["p_td"].to_numpy())[t3] ** 2
print("  I459, bottom-up plus VOE against bottom-up: " + fmt(gain(s3["bu"], s3["bu+voe"], sw3)))
print("  H189, against top-down fit from 2016: " + fmt(gain(s3["td16"], s3["bu+voe"], sw3)) + "; against top-down fit from 2021: " + fmt(gain(s3["td"], s3["bu+voe"], sw3)))

print("\n== H190: drop-one gains, offense's VOE and defense's (holds if defense less offense clears zero)")
full = se["bottom-up + VOE (shipped)"]
print("  offense's VOE (qb, back, receiver): " + fmt(gain(se["bottom-up + VOE less offense's"], full, sw)))
print("  defense's VOE (rush, run_d):        " + fmt(gain(se["bottom-up + VOE less defense's"], full, sw)))
print("  defense less offense:               " + fmt(diff_gain(full, se["bottom-up + VOE less defense's"], se["bottom-up + VOE less offense's"], sw)))
for j in ALLJ:  # each job alone, dropped from the all-jobs fit (reported)
    rest = [f for f in buf + vf_all if not f.endswith(f"_{j}")]
    sej = (y - wf(d, rest, first_train=2018))[te] ** 2
    print(f"    drop {j:8} from the all-jobs fit: " + fmt(gain(sej, se["bottom-up + VOE (all jobs)"], sw)))

print("\n== Reported: VOE's part beside the market (the market plus it, against the market alone; 19 shuffled copies)")
m = d.filter(te).with_columns(voe=pl.Series((pred["bottom-up + VOE (shipped)"] - pred["bottom-up"])[te])).drop_nulls("spread_line")
real, cop = beside_market(m, "voe")
print(f"  VOE's part of bottom-up: {fmt(real)}; copies' best {max(cop):+.2f}%, beats {sum(real[0] > x for x in cop)} of 19 (leave-one-season-out, as the first round)")

# ---------------------------------------------------------------- next season's wins
print("\n== Reported: next season's win total (team-seasons 2019-2024, walk-forward from 2017)")
gg = games(2016, 2024)
tm = pl.concat([gg.select("season", "week", "game_id", team=c("home_team"), m=c("margin")), gg.select("season", "week", "game_id", team=c("away_team"), m=-c("margin"))])
wins = tm.group_by("team", "season").agg(w=(c("m") > 0).sum() + 0.5 * (c("m") == 0).sum())
first = tm.sort("week").group_by("team", "season").agg(c("game_id").first())
elo = hist("elo").select("game_id", "home_rating", "away_rating")
el = pl.concat([first.join(gg.select("game_id", "home_team"), on="game_id").filter(c("team") == c("home_team")).join(elo, on="game_id").select("team", "season", elo=c("home_rating")),
                first.join(gg.select("game_id", "away_team"), on="game_id").filter(c("team") == c("away_team")).join(elo, on="game_id").select("team", "season", elo=c("away_rating"))])
v1 = first.join(vs, on=["game_id", "team"], how="left").select("team", "season", *ALLJ).with_columns(c(ALLJ).fill_null(0.0))
ts = wins.join(wins.select("team", season=c("season") + 1, last_w=c("w")), on=["team", "season"]).join(el, on=["team", "season"]).join(v1, on=["team", "season"]).sort("team", "season")
ts = ts.filter(c("season") >= 2017).with_columns(sw=c("season"))
t2 = ts["season"].is_in(TESTS).to_numpy()
yw = ts["w"].to_numpy()
sew = {k: (yw - wf(ts, f, y="w", first_train=2017))[t2] ** 2 for k, f in {"last wins": ["last_w"], "Elo": ["elo"], "Elo + last wins": ["elo", "last_w"],
                                                                          "Elo + last wins + VOE": ["elo", "last_w", *SHIP], "VOE alone": SHIP}.items()}
for k, v in sew.items():
    print(f"  {k:24}: misses by {np.sqrt(v.mean()):.2f} wins")
cl = ts["team"].to_numpy()[t2]  # resample teams (32 a season; season-weeks don't exist here)
print("  VOE beside Elo and last wins: " + fmt(gain(sew["Elo + last wins"], sew["Elo + last wins + VOE"], cl)) + " (resampled teams)")
