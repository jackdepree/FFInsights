# ruff: noqa: E501, I001, B026
"""D9, I605: F585 attacked: bottom-up given Elo's own preseason rating, against top-down (D9_bets.md).
The frame is team-strength's seventh look.

Run from pcf/:  python projects/retro/batches/d9_i605.py > projects/retro/batches/d9_i605.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d9_common import LAST, TESTS, Saver, by_season, elo_margin, fmt, gain, games, job_sums, team_games, to_game, wf  # noqa: E402
from common import RUNS, OUTS, bottom_up_features, top_down_features  # noqa: E402, F401

warnings.filterwarnings("ignore")
c = pl.col
SHIPV = ["v_qb", "v_back", "v_receiver", "v_rush", "v_run_d"]

g = games(2016, LAST)
# preseason rating: Elo's rating before a team's first game of the season
e = g.join(elo_margin(), on="game_id")
long = pl.concat([e.select("season", "week", team="home_team", r="home_rating"), e.select("season", "week", team="away_team", r="away_rating")])
pre = long.sort("week").group_by("season", "team").agg(prior=c("r").first())

# top_down_features reads team-efficiency's history whole; filtered here at the read instead
elo = elo_margin().select("game_id", "elo")
eff_cols = ["off_pass", "off_run", "def_pass", "def_run"]
eff = pl.scan_parquet(OUTS / RUNS["eff"] / "history.parquet").filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST).collect().select("game_id", "team", *eff_cols).unique(["game_id", "team"])
td = g.join(elo, on="game_id")
for s, side in (("h", "home_team"), ("a", "away_team")):
    td = td.join(eff.rename({k: f"{s}_{k}" for k in eff_cols}).rename({"team": side}), on=["game_id", side])
td = td.sort("game_id")
tdf = ["elo"] + [f"{s}_{k}" for s in "ha" for k in eff_cols]

bu, buf = bottom_up_features(g)
bu, _ = to_game(bu, job_sums(prefix="v_"), SHIPV)
vf = [f"{s}_{k}" for s in "ha" for k in SHIPV]
for s, side in (("h", "home_team"), ("a", "away_team")):
    bu = bu.join(pre.rename({"team": side, "prior": f"{s}_prior"}), on=["season", side], how="left")
pf = ["h_prior", "a_prior"]
d = bu.join(td.select("game_id", *tdf), on="game_id").filter(c("season") >= 2018).sort("game_id")
raw = d  # unfilled, for the per-team frame of the second outcome
d = d.with_columns([c(f).fill_null(c(f).mean()) for f in buf])  # as the seventh look
tdp = pl.DataFrame({"game_id": td["game_id"], "p_td": wf(td, tdf, first_train=2016)})
d = d.join(tdp, on="game_id").sort("game_id")
te = d["season"].is_in(TESTS).to_numpy()
y, sw, ss = d["margin"].to_numpy(), d["sw"].to_numpy()[te], d["season"].to_numpy()[te]
pred = {"top-down": d["p_td"].to_numpy()}
for k, f in {"bottom-up": buf, "bottom-up + VOE": buf + vf, "bottom-up + prior": buf + pf, "bottom-up + VOE + prior": buf + vf + pf, "prior alone": pf}.items():
    pred[k] = wf(d, f, first_train=2018)
se = {k: (y - v)[te] ** 2 for k, v in pred.items()}
save = Saver("d9_i605")
print(f"games 2019-2024: {te.sum()}")
for k, v in se.items():
    print(f"  {k:26s} misses by {np.sqrt(v.mean()):.3f} points (root mean squared)")
print("\n== Margin: against top-down (F585 breaks on a tie or better)")
for k, label in (("bottom-up + VOE + prior", "PASS RULE: bottom-up + VOE + prior"), ("bottom-up + VOE", "bottom-up + VOE (F585)"), ("bottom-up + prior", "bottom-up + prior"), ("bottom-up", "bottom-up"), ("prior alone", "prior alone")):
    print(f"  {label}: {fmt(gain(se['top-down'], se[k], sw))}")
    save.add(f"{label} vs top-down", by_season(se["top-down"], se[k], ss))
print(f"  the prior added to bottom-up + VOE: {fmt(gain(se['bottom-up + VOE'], se['bottom-up + VOE + prior'], sw))}")
save.add("prior added to bottom-up + VOE", by_season(se["bottom-up + VOE"], se["bottom-up + VOE + prior"], ss))

print("\n== Second outcome: a team's offensive EPA a play, bottom-up + VOE + prior against top-down")
per_cols = sorted({f[2:] for f in buf + vf + pf})
tcols = sorted({f[2:] for f in tdf if f != "elo"})
rows = []
for me, op, sign in (("h", "a", 1.0), ("a", "h", -1.0)):
    team = "home_team" if me == "h" else "away_team"
    rows.append(raw.select("game_id", "season", "sw", team=c(team), home=pl.lit(sign), elo=sign * c("elo"),
                         *[c(f"{me}_{k}").alias(f"own_{k}") for k in per_cols], *[c(f"{op}_{k}").alias(f"opp_{k}") for k in per_cols],
                         *[c(f"{me}_{k}").alias(f"own_{k}_td") for k in tcols], *[c(f"{op}_{k}").alias(f"opp_{k}_td") for k in tcols]))
# a part with no reading is average: ONE value for home and away rows alike (two different fills made
# a near-constant training column that blew up on the first season with real readings)
t = pl.concat(rows)
for k in per_cols:
    fill = t[f"own_{k}"].mean()
    t = t.with_columns(c(f"own_{k}", f"opp_{k}").fill_null(fill))
t = t.join(team_games(2018).select("game_id", "team", "off_epa"), on=["game_id", "team"]).drop_nulls("off_epa").sort("game_id", "team")
bf = ["home"] + [f"{s}_{k}" for s in ("own", "opp") for k in per_cols]
tf = ["home", "elo"] + [f"{s}_{k}_td" for s in ("own", "opp") for k in tcols]
tt = t["season"].is_in(TESTS).to_numpy()
yy = t["off_epa"].to_numpy()
a = (yy - wf(t, tf, y="off_epa", first_train=2018))[tt] ** 2
b = (yy - wf(t, bf, y="off_epa", first_train=2018))[tt] ** 2
nop = [f for f in bf if not f.endswith("prior")]
b0 = (yy - wf(t, nop, y="off_epa", first_train=2018))[tt] ** 2
print(f"  SECOND: against top-down: {fmt(gain(a, b, t['sw'].to_numpy()[tt]))}")
save.add("EPA: bottom-up + VOE + prior vs top-down", by_season(a, b, t["season"].to_numpy()[tt]))
print(f"  without the prior, against top-down: {fmt(gain(a, b0, t['sw'].to_numpy()[tt]))}")
save.write()
