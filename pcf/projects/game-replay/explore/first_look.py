# ruff: noqa: E501
"""game-replay, the first look (2026-12-01): the noise ceiling, then H158 by luck accounting (the earned margin) and
the EPA margin. Discovery only, regular seasons 2006-2024 (the 2025 vault untouched). Pass rules: BRIEF.md, written
before this ran.

Luck items, each swapped for the league's rate in its season and valued in points (expected points where a play
changes possession or keeps it):
  - fumbles on runs and passes: lost against the league's loss rate per fumble, valued at the league's mean EPA of a
    lost fumble minus a kept one;
  - field goals: made against a per-season logistic on distance, x 3 points; extra points against the season's rate,
    x 1; two-point tries against the season's rate, x 2;
  - fourth-down tries (runs and passes on 4th down): converted against the league's rate by distance band, valued at
    the band's mean EPA of a conversion minus a failure;
  - return touchdowns (kick, punt, interception and fumble returns): scored against the league's mean per team-game,
    x 5 points (a touchdown's 7 less a drive's ~2).
A team's luck is its own items' sum; the earned margin = the real margin - (its luck - the opponent's luck).
The EPA margin = the team's offensive EPA (all its plays with EPA) minus the opponent's.
Forecasts: next game's home margin from each team's previous 8 games' mean (across seasons, pulled to 0 by 4 games),
leave-one-season-out, 2008-2024 (2006-2007 the burn-in). Gains: percent of the base's squared error; 90% intervals
from 2000 resamples of season-weeks. Elo: its walk-forward margin history (registry run 21082e26, 2016-2024).

Run from pcf/:  python projects/game-replay/explore/first_look.py > projects/game-replay/explore/first_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
FIRST, LAST = 2006, 2024
B = 2000
SEED = get_config().seed
OUT = get_config().zone("interim") / "game-replay"
OUT.mkdir(parents=True, exist_ok=True)
CFG = get_config()
src = Gateway().source

pb = src.part("play", "pbp").filter((c("season_type") == "REG") & c("season").is_between(FIRST, LAST))
pb = pb.select("game_id", "play_id", "season", "week", "home_team", "away_team", "posteam", "defteam", "play_type", "epa", "down", "ydstogo",
               "fumble", "fumble_lost", "field_goal_result", "kick_distance", "extra_point_result", "two_point_conv_result",
               "fourth_down_converted", "fourth_down_failed", "return_touchdown", "td_team", "home_score", "away_score", "spread_line")
games = pb.group_by("game_id", "season", "week", "home_team", "away_team").agg(c("home_score").max(), c("away_score").max(), c("spread_line").first()).sort("game_id")
print(f"Regular-season games {FIRST}-{LAST}: {games.height:,}")

# ---------------------------------------------------------------- luck items
sc = pb.filter(c("play_type").is_in(["run", "pass"]))
fum = sc.filter(c("fumble") == 1).with_columns(lost=c("fumble_lost").cast(pl.Float64))
fr = fum.group_by("season").agg(p=c("lost").mean(), v=c("epa").filter(c("lost") == 1).mean() - c("epa").filter(c("lost") == 0).mean())
fum = fum.join(fr, on="season").with_columns(luck=(c("lost") - c("p")) * c("v"), team=c("posteam"))
print(f"fumbles on runs and passes: {fum.height:,}; lost {fum['lost'].mean():.1%}; a lost one is worth {fr['v'].mean():+.2f} points against a kept one")

fg = pb.filter(c("field_goal_result").is_not_null()).with_columns(made=(c("field_goal_result") == "made").cast(pl.Float64), d=c("kick_distance").cast(pl.Float64))
ps = []
for s in range(FIRST, LAST + 1):
    t = fg.filter(c("season") == s)
    x, y = t["d"].to_numpy(), t["made"].to_numpy()
    b = np.zeros(2)
    for _ in range(50):  # logistic by Newton steps
        z = b[0] + b[1] * (x - 40)
        p = 1 / (1 + np.exp(-z))
        g = np.array([(y - p).sum(), ((y - p) * (x - 40)).sum()])
        w = p * (1 - p)
        H = np.array([[w.sum(), (w * (x - 40)).sum()], [(w * (x - 40)).sum(), (w * (x - 40) ** 2).sum()]])
        b = b + np.linalg.solve(H, g)
    ps.append(t.with_columns(p=pl.Series(1 / (1 + np.exp(-(b[0] + b[1] * (x - 40)))))))
fg = pl.concat(ps).with_columns(luck=(c("made") - c("p")) * 3, team=c("posteam"))
xp = pb.filter(c("extra_point_result").is_not_null()).with_columns(ok=(c("extra_point_result") == "good").cast(pl.Float64))
xp = xp.with_columns(luck=(c("ok") - c("ok").mean().over("season")) * 1, team=c("posteam"))
tp = pb.filter(c("two_point_conv_result").is_not_null()).with_columns(ok=(c("two_point_conv_result") == "success").cast(pl.Float64))
tp = tp.with_columns(luck=(c("ok") - c("ok").mean().over("season")) * 2, team=c("posteam"))
f4 = sc.filter((c("down") == 4) & c("fourth_down_converted").is_not_null()).with_columns(
    conv=c("fourth_down_converted").cast(pl.Float64),
    band=pl.when(c("ydstogo") <= 1).then(0).when(c("ydstogo") <= 2).then(1).when(c("ydstogo") <= 5).then(2).otherwise(3))
f4r = f4.group_by("band").agg(p=c("conv").mean(), v=c("epa").filter(c("conv") == 1).mean() - c("epa").filter(c("conv") == 0).mean())
f4 = f4.join(f4r, on="band").with_columns(luck=(c("conv") - c("p")) * c("v"), team=c("posteam"))
rt = pb.filter(c("return_touchdown") == 1).group_by("game_id", team=c("td_team")).agg(n=pl.len())
print(f"field goals {fg.height:,} (made {fg['made'].mean():.1%}); extra points {xp.height:,}; two-point tries {tp.height:,}; fourth-down tries {f4.height:,}; return TDs {rt['n'].sum():,}")

# ---------------------------------------------------------------- team-game table
tg = pl.concat([
    games.select("game_id", "season", "week", team=c("home_team"), opp=c("away_team"), pf=c("home_score"), pa=c("away_score"), home=pl.lit(1)),
    games.select("game_id", "season", "week", team=c("away_team"), opp=c("home_team"), pf=c("away_score"), pa=c("home_score"), home=pl.lit(0)),
]).with_columns(margin=(c("pf") - c("pa")).cast(pl.Float64))
items = {"fum": fum, "fg": fg, "xp": xp, "tp": tp, "f4": f4}
for k, t in items.items():
    tg = tg.join(t.group_by("game_id", "team").agg(c("luck").sum().alias(k)), on=["game_id", "team"], how="left")
rtg = tg.select("game_id", "team", "season").join(rt, on=["game_id", "team"], how="left").with_columns(n=c("n").fill_null(0))
rtg = rtg.with_columns(rtd=(c("n") - c("n").mean().over("season")) * 5)
tg = tg.join(rtg.select("game_id", "team", "rtd"), on=["game_id", "team"], how="left")
LUCK = ["fum", "fg", "xp", "tp", "f4", "rtd"]
tg = tg.with_columns([c(k).fill_null(0.0) for k in LUCK]).with_columns(luck=pl.sum_horizontal(LUCK))
epa = pb.filter(c("epa").is_not_null() & c("posteam").is_not_null()).group_by("game_id", team=c("posteam")).agg(epa=c("epa").sum())
tg = tg.join(epa, on=["game_id", "team"], how="left").with_columns(epa=c("epa").fill_null(0.0))
opp = tg.select("game_id", opp=c("team"), o_luck=c("luck"), o_epa=c("epa"), **{f"o_{k}": c(k) for k in LUCK})
tg = tg.join(opp, on=["game_id", "opp"]).with_columns(
    mluck=c("luck") - c("o_luck"), epa_m=c("epa") - c("o_epa"),
    **{f"m_{k}": c(k) - c(f"o_{k}") for k in LUCK},
).with_columns(earned=c("margin") - c("mluck")).sort("team", "season", "week")
tg.write_parquet(OUT / "team_games.parquet")

print("\n== The luck items: how much each swings a game's margin (sd, points; team-games) ==")
print("   " + ", ".join(f"{k} {tg[f'm_{k}'].std():.2f}" for k in LUCK) + f"; all together {tg['mluck'].std():.2f}; the real margin's sd {tg['margin'].std():.2f}")
print(f"   r of the real margin with: the earned margin {np.corrcoef(tg['margin'], tg['earned'])[0, 1]:.3f}, the EPA margin {np.corrcoef(tg['margin'], tg['epa_m'])[0, 1]:.3f}; earned with EPA {np.corrcoef(tg['earned'], tg['epa_m'])[0, 1]:.3f}")


def r(x, y):
    return float(np.corrcoef(np.asarray(x, float), np.asarray(y, float))[0, 1])


print("\n== Consistency (team-seasons: odd against even weeks; season to season) ==")
for k in ("margin", "earned", "epa_m", "mluck", "m_fum", "m_fg", "m_xp", "m_tp", "m_f4", "m_rtd"):
    h = tg.group_by("team", "season", odd=c("week") % 2 == 1).agg(v=c(k).mean())
    j = h.filter(c("odd")).join(h.filter(~c("odd")), on=["team", "season"], suffix="_e")
    s = tg.group_by("team", "season").agg(v=c(k).mean())
    s2 = s.join(s.select("team", c("season") - 1, v_n=c("v")), on=["team", "season"])
    print(f"   {k:<8} split-half r {r(j['v'], j['v_e']):+.3f}   season to season r {r(s2['v'], s2['v_n']):+.3f}")

# ---------------------------------------------------------------- forecasts
K = 4.0
for k in ("margin", "earned", "epa_m", "mluck"):
    tg = tg.with_columns((c(k).shift(1).rolling_sum(8, min_samples=1).over("team") / (c(k).shift(1).is_not_null().cast(pl.Float64).rolling_sum(8, min_samples=1).over("team") + K)).fill_null(0.0).alias(f"{k}8"))
h_ = tg.filter(c("home") == 1).select("game_id", "season", "week", "margin", *[c(f"{k}8").alias(f"h_{k}8") for k in ("margin", "earned", "epa_m", "mluck")], "opp")
a_ = tg.filter(c("home") == 0).select("game_id", *[c(f"{k}8").alias(f"a_{k}8") for k in ("margin", "earned", "epa_m", "mluck")])
gm = h_.join(a_, on="game_id").join(games.select("game_id", "spread_line"), on="game_id").with_columns(
    **{f"d_{k}": c(f"h_{k}8") - c(f"a_{k}8") for k in ("margin", "earned", "epa_m", "mluck")}
).filter(c("season") >= 2008).sort("game_id")
elo_p = CFG.zone("outputs") / "elo" / "margin" / "21082e26cec94ea1920081554197d201" / "history.parquet"
elo = pl.read_parquet(elo_p).filter(c("quantity") == "home_margin").select("game_id", elo=c("mean"))
gm = gm.join(elo, on="game_id", how="left")
print(f"\n== H158: next game's home margin from each team's previous 8 (games {gm.height:,}, 2008-2024) ==")


def loso(df, feats):
    s = df["season"].to_numpy()
    X = np.column_stack([np.ones(df.height)] + [df[f].to_numpy().astype(float) for f in feats])
    Y = df["margin"].to_numpy().astype(float)
    p = np.full(df.height, np.nan)
    for t in np.unique(s):
        b, *_ = np.linalg.lstsq(X[s != t], Y[s != t], rcond=None)
        p[s == t] = X[s == t] @ b
    return (Y - p) ** 2


def gain(df, new, base):
    en, eb = loso(df, new), loso(df, base)
    k = df.select("season", "week").with_columns(i=pl.int_range(pl.len())).group_by("season", "week", maintain_order=True).agg("i")["i"].to_list()
    a = np.array([en[i].sum() for i in k])
    b = np.array([eb[i].sum() for i in k])
    g = np.random.default_rng(SEED)
    bs = [1 - a[j].sum() / b[j].sum() for j in (g.integers(0, len(k), len(k)) for _ in range(B))]
    lo, hi = np.percentile(bs, [5, 95])
    return f"{100 * (1 - en.sum() / eb.sum()):+.2f}% (90% {100 * lo:+.2f}% to {100 * hi:+.2f}%)"


var0 = float(((gm["margin"] - gm["margin"].mean()) ** 2).mean())
print(f"   the home edge alone leaves {var0:.1f} (sd {np.sqrt(var0):.1f} points); the spread removes {100 * (1 - float(((gm['margin'] - gm['spread_line']) ** 2).mean()) / var0):.1f}% of it")
print(f"   the real margin's last 8 removes {100 * (1 - loso(gm, ['d_margin']).sum() / loso(gm, []).sum()):.1f}%; the earned {100 * (1 - loso(gm, ['d_earned']).sum() / loso(gm, []).sum()):.1f}%; the EPA margin {100 * (1 - loso(gm, ['d_epa_m']).sum() / loso(gm, []).sum()):.1f}%")
print(f"   H158 (luck accounting): the earned margin against the real margin: {gain(gm, ['d_earned'], ['d_margin'])}")
print(f"   the EPA margin against the real margin: {gain(gm, ['d_epa_m'], ['d_margin'])}; the earned against the EPA margin: {gain(gm, ['d_earned'], ['d_epa_m'])}")
print(f"   the earned and the EPA margin together against the EPA margin alone: {gain(gm, ['d_earned', 'd_epa_m'], ['d_epa_m'])}")
print(f"   the luck itself as an input beside the real margin (should be negative if luck doesn't repeat): {gain(gm, ['d_margin', 'd_mluck'], ['d_margin'])}")
for s0 in (2008, 2020):
    sub = gm.filter(c("season") >= s0)
    print(f"   seasons {s0}-2024: earned against real {gain(sub, ['d_earned'], ['d_margin'])}")
ge = gm.drop_nulls("elo")
print(f"\n   pays, beside Elo (2016-2024, {ge.height:,} games): Elo alone removes {100 * (1 - loso(ge, ['elo']).sum() / loso(ge, []).sum()):.1f}%;")
print(f"   the earned margin beside Elo {gain(ge, ['elo', 'd_earned'], ['elo'])}; the real margin beside Elo {gain(ge, ['elo', 'd_margin'], ['elo'])}; the EPA margin beside Elo {gain(ge, ['elo', 'd_epa_m'], ['elo'])}")
print(f"   the luck beside Elo {gain(ge, ['elo', 'd_mluck'], ['elo'])}")
gs = gm.drop_nulls("spread_line")
print(f"   beside the closing spread ({gs.height:,} games): the earned margin {gain(gs, ['spread_line', 'd_earned'], ['spread_line'])}; the luck {gain(gs, ['spread_line', 'd_mluck'], ['spread_line'])}; the EPA margin {gain(gs, ['spread_line', 'd_epa_m'], ['spread_line'])}")

# ---------------------------------------------------------------- the noise ceiling and the items one at a time
print("\n== The noise ceiling: room in next game's margin (team-games, 2008-2024) ==")
t2 = tg.filter(c("season") >= 2008).with_columns(n=pl.len().over("team", "season"), sm=c("margin").sum().over("team", "season"))
t2 = t2.with_columns(other=(c("sm") - c("margin")) / (c("n") - 1))  # the team-season's other games: a hindsight oracle without the game itself
dm = (t2["margin"] - t2["margin"].mean()).to_numpy()
do = (t2["other"] - t2["other"].mean()).to_numpy()
room = float((dm * do).mean() / (dm ** 2).mean())
print(f"   the team-season's true level (the covariance of a game with its season's other games) holds {100 * room:.1f}% of a game's squared margin;")
print("   a game's margin is that true level plus the rest, so no rating can remove more than about this share (the opponent's level adds about as much again in a matchup)")
print(f"   the forecasts above, for scale: the real margin's last 8 removes 12.4%, Elo 15.9%, the spread 18.9%")

print("\n== Each luck item alone: the margin without it, against the real margin (next game's margin, last 8) ==")
for k in LUCK:
    tg = tg.with_columns((c("margin") - c(f"m_{k}")).alias(f"x_{k}"))
    tg = tg.with_columns((c(f"x_{k}").shift(1).rolling_sum(8, min_samples=1).over("team") / (c(f"x_{k}").shift(1).is_not_null().cast(pl.Float64).rolling_sum(8, min_samples=1).over("team") + K)).fill_null(0.0).alias(f"x_{k}8"))
hh = tg.filter(c("home") == 1).select("game_id", *[c(f"x_{k}8").alias(f"h_{k}") for k in LUCK])
aa = tg.filter(c("home") == 0).select("game_id", *[c(f"x_{k}8").alias(f"a_{k}") for k in LUCK])
gm = gm.join(hh, on="game_id").join(aa, on="game_id").with_columns(**{f"dx_{k}": c(f"h_{k}") - c(f"a_{k}") for k in LUCK}).sort("game_id")
for k in LUCK:
    print(f"   without {k:<4}: {gain(gm, [f'dx_{k}'], ['d_margin'])}")
