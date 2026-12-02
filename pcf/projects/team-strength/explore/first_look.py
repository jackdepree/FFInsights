# ruff: noqa: E501
"""team-strength, the first look (2026-12-02): the noise ceiling, top-down and bottom-up forecasts of next game's
margin, the market as the benchmark, and H166-H168. Pass rules: BRIEF.md, written and committed (58ff60a) before
this ran. Discovery only, regular seasons 2016-2024 (bottom-up 2019-2024); the 2025 vault untouched.

Top-down: Elo's margin and team-efficiency's four unit ratings for each side (offensive and defensive passing and
rushing, opponent-adjusted EPA a play), ridge, leave-one-season-out.
Bottom-up: qb-talent's value in points (and the backup flag), line-play's pass and run ratings, dline-play's front
pass and run ratings and the offense's matchup pressure, for each side; ridge (rung 1), with chosen matchup
interactions (rung 2), trees (rung 3, 5 seeds).

Run from pcf/ (PCF_DATA_DIR set):  python projects/team-strength/explore/first_look.py > projects/team-strength/explore/first_look.txt
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

sys.path.insert(0, "projects/team-strength/explore")
from common import SEED, beside_market, bottom_up_features, c, fmt, gain, games, lazy, loso, src, top_down_features  # noqa: E402

g = games(2016, 2024)
print(f"Regular-season games 2016-2024: {g.height:,}")
m = g["margin"].to_numpy()
r = np.corrcoef(g["spread_line"].to_numpy(), m)[0, 1]
print(f"The closing spread against the home margin: r {r:+.3f} (positive: spread_line is the home side's expected margin)")

# ---------------------------------------------------------------- the noise ceiling
print("\n== The noise ceiling")
se_mkt = (m - g["spread_line"].to_numpy()) ** 2
print(f"The market's miss: {np.sqrt(se_mkt.mean()):.2f} points a game (root mean square); the margin's own spread {m.std():.2f}")
pb = lazy(src.part("play", "pbp")).filter((c("season_type") == "REG") & c("season").is_between(2016, 2024) & c("play_type").is_in(["run", "pass"]) & c("epa").is_not_null())
pb = pb.select("game_id", "season", "week", "posteam", "defteam", "home_team", "epa", "pass", "rush")
tg = pb.group_by("game_id", "season", "week", "posteam", "home_team").agg(epa=c("epa").sum(), n=pl.len(),
        pass_epa=c("epa").filter(c("pass") == 1).mean(), run_epa=c("epa").filter(c("rush") == 1).mean())
he = tg.filter(c("posteam") == c("home_team")).select("game_id", h=c("epa"))
ae = tg.filter(c("posteam") != c("home_team")).select("game_id", a=c("epa"))
ge = g.join(he, on="game_id").join(ae, on="game_id").with_columns(epa_margin=c("h") - c("a"))
r2 = np.corrcoef(ge["epa_margin"].to_numpy(), ge["margin"].to_numpy())[0, 1] ** 2
print(f"Hindsight: the game's own EPA margin explains {r2:.0%} of its margin; the closing spread explains {r**2:.0%} before kickoff")
# split-half repeatability of the four units within a season (odd against even games)
tg = tg.sort("posteam", "season", "week").with_columns(k=pl.int_range(pl.len()).over("posteam", "season") % 2)
dg = pb.group_by("game_id", "season", "week", "defteam").agg(dpass=c("epa").filter(c("pass") == 1).mean(), drun=c("epa").filter(c("rush") == 1).mean())
dg = dg.sort("defteam", "season", "week").with_columns(k=pl.int_range(pl.len()).over("defteam", "season") % 2)
for name, d, team, col in [("offensive passing", tg, "posteam", "pass_epa"), ("offensive rushing", tg, "posteam", "run_epa"), ("defensive passing", dg, "defteam", "dpass"), ("defensive rushing", dg, "defteam", "drun")]:
    h = d.group_by(team, "season", "k").agg(v=c(col).mean()).pivot(on="k", index=[team, "season"], values="v").drop_nulls()
    rr = np.corrcoef(h["0"].to_numpy(), h["1"].to_numpy())[0, 1]
    print(f"  split halves within a season, {name} EPA a play: r {rr:.2f} (Spearman-Brown, whole season {2 * rr / (1 + rr):.2f})")

# ---------------------------------------------------------------- top-down
print("\n== Top-down (2016-2024)")
td, tdf = top_down_features(g)
print(f"games with Elo and team-efficiency: {td.height:,}")
y = td["margin"].to_numpy()
sw = td["sw"].to_numpy()
mk = td["spread_line"].to_numpy()
td = td.with_columns(td_elo=pl.Series(loso(td, ["elo"], alpha=1e-6)), td_units=pl.Series(loso(td, tdf[1:])), td=pl.Series(loso(td, tdf)))
for k in ["td_elo", "td_units", "td"]:
    se = (y - td[k].to_numpy()) ** 2
    print(f"  {k:9}: misses by {np.sqrt(se.mean()):.2f}; against the market alone {fmt(gain((y - mk) ** 2, se, sw))}")
print(f"  Elo's raw mean: sd {td['elo'].std():.2f}, r with the spread {np.corrcoef(td['elo'].to_numpy(), mk)[0, 1]:.3f}")
print("  The units beside Elo: " + fmt(gain((y - td["td_elo"].to_numpy()) ** 2, (y - td["td"].to_numpy()) ** 2, sw)))

# ---------------------------------------------------------------- bottom-up
print("\n== Bottom-up and the combination (2019-2024, the seasons every part covers)")
bu, buf = bottom_up_features(td.select("game_id", "season", "week", "home_team", "away_team", "margin", "sw", "spread_line", "elo", *tdf[1:], "td", "td_elo"))
bu = bu.filter(c("season") >= 2019).drop_nulls(buf)
print(f"games with every part: {bu.height:,}")
inter = [("h_lp", "a_fp"), ("a_lp", "h_fp"), ("h_lr", "a_fru"), ("a_lr", "h_fru"), ("h_qb", "a_fp"), ("a_qb", "h_fp"), ("h_mp", "h_qb"), ("a_mp", "a_qb")]
bu = bu.with_columns([(c(a) * c(b)).alias(f"{a}x{b}") for a, b in inter])
ints = [f"{a}x{b}" for a, b in inter]
y = bu["margin"].to_numpy()
sw = bu["sw"].to_numpy()
mk = bu["spread_line"].to_numpy()
# the top-down forecast refit on the same seasons (fair to both)
bu = bu.with_columns(TD=pl.Series(loso(bu, tdf)), BU=pl.Series(loso(bu, buf)), BUi=pl.Series(loso(bu, buf + ints)), BOTH=pl.Series(loso(bu, tdf + buf)), ELO=pl.Series(loso(bu, ["elo"], alpha=1e-6)))
trees = []
for s in range(5):
    trees.append(loso(bu, buf, model=lambda s=s: HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, random_state=SEED + s)))
trees = np.array(trees)
bu = bu.with_columns(BUt=pl.Series(trees.mean(0)))
tse = ((y[None, :] - trees) ** 2).mean(1)
print(f"  fitting noise, trees over 5 seeds: root mean square {np.sqrt(tse).min():.3f} to {np.sqrt(tse).max():.3f}")
se = {k: (y - bu[k].to_numpy()) ** 2 for k in ["ELO", "TD", "BU", "BUi", "BUt", "BOTH"]}
se["MKT"] = (y - mk) ** 2
for k in ["MKT", "ELO", "TD", "BU", "BUi", "BUt", "BOTH"]:
    print(f"  {k:4}: misses by {np.sqrt(se[k].mean()):.3f}; against the market alone {fmt(gain(se['MKT'], se[k], sw))}; against Elo {fmt(gain(se['ELO'], se[k], sw))}")
print("  the ladder: interactions against plain bottom-up " + fmt(gain(se["BU"], se["BUi"], sw)) + "; trees against plain " + fmt(gain(se["BU"], se["BUt"], sw)))

print("\n== H166: the combination against each alone (next game's margin)")
print("  against top-down alone: " + fmt(gain(se["TD"], se["BOTH"], sw)))
print("  against bottom-up alone: " + fmt(gain(se["BU"], se["BOTH"], sw)))

print("\n== H167: do the parts add up to the whole?")
tdv, buv = bu["TD"].to_numpy(), bu["BU"].to_numpy()
X = np.c_[np.ones_like(buv), buv]
b = np.linalg.lstsq(X, tdv, rcond=None)[0]
rng = np.random.default_rng(SEED)
u, inv = np.unique(sw, return_inverse=True)
bs = []
for _ in range(1000):
    pick = rng.integers(0, len(u), len(u))
    idx = np.concatenate([np.where(inv == k)[0] for k in pick])
    bs.append(np.linalg.lstsq(X[idx], tdv[idx], rcond=None)[0][1])
print(f"  top-down's forecast on bottom-up's: slope {b[1]:.2f} (90% {np.quantile(bs, 0.05):.2f} to {np.quantile(bs, 0.95):.2f}); r {np.corrcoef(tdv, buv)[0, 1]:.2f}, so the sum explains {np.corrcoef(tdv, buv)[0, 1] ** 2:.0%} of top-down's spread")
print("  adding top-down to bottom-up (BOTH against BU): " + fmt(gain(se["BU"], se["BOTH"], sw)))

print("\n== H168: where the two views disagree by 3+ points, is top-down closer?")
dis = np.abs(tdv - buv) >= 3
print(f"  games: {dis.sum()} of {len(dis)}")
print(f"  top-down misses by {np.sqrt(se['TD'][dis].mean()):.2f}, bottom-up by {np.sqrt(se['BU'][dis].mean()):.2f}, the market by {np.sqrt(se['MKT'][dis].mean()):.2f}")
print("  top-down's gain over bottom-up there: " + fmt(gain(se["BU"][dis], se["TD"][dis], sw[dis])))
for thr in (2, 4):
    d2 = np.abs(tdv - buv) >= thr
    print(f"  (at {thr}+ points, {d2.sum()} games: " + fmt(gain(se["BU"][d2], se["TD"][d2], sw[d2])) + ")")

print("\n== Beside the market (the market plus each, against the market alone; 19 copies shuffled within season-week)")
for k in ["ELO", "TD", "BU", "BOTH"]:
    real, cop = beside_market(bu, k)
    print(f"  {k:4}: {fmt(real)}; copies' best {max(cop):+.2f}%, beats {sum(real[0] > x for x in cop)} of 19")

print("\n== By season (squared-error gain against the market alone; TD, BU, BOTH)")
for s in sorted(bu["season"].unique().to_list()):
    i = bu["season"].to_numpy() == s
    row = [100 * (1 - se[k][i].sum() / se["MKT"][i].sum()) for k in ["TD", "BU", "BOTH"]]
    print(f"  {s}: " + ", ".join(f"{v:+.2f}%" for v in row))

print("\n== Early and late (weeks 1-4 against 5 on; gain of BOTH over TD)")
wk = bu["week"].to_numpy()
for lab, i in [("weeks 1-4", wk <= 4), ("weeks 5+", wk >= 5)]:
    print(f"  {lab}: {i.sum()} games; " + fmt(gain(se["TD"][i], se["BOTH"][i], sw[i])) + f"; market against TD {fmt(gain(se['TD'][i], se['MKT'][i], sw[i]))}")
