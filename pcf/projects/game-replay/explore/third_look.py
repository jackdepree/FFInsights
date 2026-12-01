# ruff: noqa: E501
"""game-replay, the third look (2026-12-01): within the game. H159 (the first quarter and the second), H160 (momentum
after a big turnover), H161 (halftime adjustments with the same coach). Regular seasons 2006-2024. Pass rules: BRIEF.md.

Measures, all from scrimmage plays (runs and passes with EPA), from one side's view: its offense's EPA a play counts
plus, the opponent's offense's counts minus ("the EPA margin a play").
  - H159: each game's first-quarter and second-quarter EPA margins a play (the home side's view, one row a game);
    the partial r beyond what was known before kickoff: the closing spread and both teams' last-8 EPA margins (and
    Elo's forecast, 2016 on). A side check also takes out the score at the end of the first quarter.
  - H160: every drive start with at least three drives left in the game. The side is the team that gets the ball.
    The outcome is its EPA margin a play over that drive and the next two. Expectation: the spread from its view,
    its EPA margin a play in the game so far (turnover plays left out, so the
    big turnover itself doesn't count as form), the score, the time left, and the score x time. The momentum effect is
    the coefficient on "this drive follows a big turnover" (an interception or a lost fumble that moved the win chance
    by 10+ points: nflverse's win chance, used only to pick the plays). The placebo: the same coefficient on drive
    starts picked at random (the same count); and on drives that follow a punt, for contrast.
  - H161: each team-game's second-half minus first-half EPA margin a play, plays with the win chance between 5% and
    95% only (garbage time out), the halftime score and the spread taken out by a regression; a team-season's mean;
    repeated season to season, apart for the same head coach and after a change; and odd against even weeks.
Intervals: 90%, from 2000 resamples of season-weeks (H159, H160) or of team-season pairs (H161).

Run from pcf/:  python projects/game-replay/explore/third_look.py > projects/game-replay/explore/third_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
FIRST, LAST = 2006, 2024
B = 2000
CFG = get_config()
SEED = CFG.seed
OUT = CFG.zone("interim") / "game-replay"
src = Gateway().source

pb = src.part("play", "pbp").filter((c("season_type") == "REG") & c("season").is_between(FIRST, LAST)).select(
    "game_id", "play_id", "season", "week", "home_team", "away_team", "posteam", "defteam", "play_type", "epa", "wpa", "wp", "qtr", "game_half",
    "fixed_drive", "game_seconds_remaining", "posteam_score", "defteam_score", "interception", "fumble_lost", "home_coach", "away_coach",
    "fixed_drive_result", "spread_line").sort("game_id", "play_id")
sc = pb.filter(c("play_type").is_in(["run", "pass"]) & c("epa").is_not_null() & c("posteam").is_not_null())
games = pb.group_by("game_id").agg(c("season").first(), c("week").first(), c("home_team").first(), c("away_team").first(), c("spread_line").first(),
                                   c("home_coach").first(), c("away_coach").first()).sort("game_id")
tg = pl.read_parquet(OUT / "team_games.parquet").sort("team", "season", "week")
K = 4.0
tg = tg.with_columns((c("epa_m").shift(1).rolling_sum(8, min_samples=1).over("team") / (c("epa_m").shift(1).is_not_null().cast(pl.Float64).rolling_sum(8, min_samples=1).over("team") + K)).fill_null(0.0).alias("epa8"))
elo = pl.read_parquet(CFG.zone("outputs") / "elo" / "margin" / "21082e26cec94ea1920081554197d201" / "history.parquet").filter(c("quantity") == "home_margin").select("game_id", elo=c("mean"))
games = games.join(tg.filter(c("home") == 1).select("game_id", h_epa8=c("epa8")), on="game_id", how="left").join(
    tg.filter(c("home") == 0).select("game_id", a_epa8=c("epa8")), on="game_id", how="left").join(elo, on="game_id", how="left")


def r(x, y):
    return float(np.corrcoef(np.asarray(x, float), np.asarray(y, float))[0, 1])


def resid(y, X):
    X = np.column_stack([np.ones(len(y))] + list(X))
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return y - X @ b


def boot_clusters(df, fn, key=("season", "week")):
    k = df.select(*key).with_columns(i=pl.int_range(pl.len())).group_by(*key, maintain_order=True).agg("i")["i"].to_list()
    g = np.random.default_rng(SEED)
    vals = []
    for _ in range(B):
        j = np.concatenate([k[t] for t in g.integers(0, len(k), len(k))])
        vals.append(fn(j))
    return np.percentile(vals, [5, 95])


# ---------------------------------------------------------------- H159: the first quarter and the second
q = sc.filter(c("qtr").is_in([1.0, 2.0])).with_columns(s=pl.when(c("posteam") == c("home_team")).then(1.0).otherwise(-1.0))
q = q.group_by("game_id", "qtr").agg(m=(c("s") * c("epa")).mean(), n=pl.len()).pivot(on="qtr", index="game_id", values="m")
q = q.rename({"1.0": "q1", "2.0": "q2"}).drop_nulls().join(games, on="game_id").drop_nulls(["spread_line"]).sort("game_id")
end1 = pb.filter(c("qtr") == 2.0).group_by("game_id").agg(
    sd1=pl.when(c("posteam") == c("home_team")).then(c("posteam_score") - c("defteam_score")).otherwise(c("defteam_score") - c("posteam_score")).drop_nulls().first())
q = q.join(end1, on="game_id", how="left").with_columns(c("sd1").fill_null(0)).sort("game_id")
print(f"== H159: the first quarter's EPA margin a play and the second's (games {q.height:,}, the home side's view) ==")
Q1, Q2 = q["q1"].to_numpy(), q["q2"].to_numpy()
pre = [q["spread_line"].to_numpy().astype(float), q["h_epa8"].to_numpy(), q["a_epa8"].to_numpy()]
e1, e2 = resid(Q1, pre), resid(Q2, pre)
print(f"   raw r {r(Q1, Q2):+.3f}; beyond the spread and both teams' last 8 (the partial r) {r(e1, e2):+.3f}")
lo, hi = boot_clusters(q, lambda j: r(e1[j], e2[j]))
print(f"   H159 the partial r: {r(e1, e2):+.3f} (90% {lo:+.3f} to {hi:+.3f})")
ge = q.drop_nulls("elo")
pe = [ge["spread_line"].to_numpy().astype(float), ge["h_epa8"].to_numpy(), ge["a_epa8"].to_numpy(), ge["elo"].to_numpy()]
f1, f2 = resid(ge["q1"].to_numpy(), pe), resid(ge["q2"].to_numpy(), pe)
lo2, hi2 = boot_clusters(ge, lambda j: r(f1[j], f2[j]))
print(f"   with Elo too (2016-2024, {ge.height:,} games): {r(f1, f2):+.3f} (90% {lo2:+.3f} to {hi2:+.3f})")
h1, h2 = resid(ge["q1"].to_numpy(), pe[:3]), resid(ge["q2"].to_numpy(), pe[:3])
lo3, hi3 = boot_clusters(ge, lambda j: r(h1[j], h2[j]))
print(f"   the same seasons without Elo (is it Elo or the seasons?): {r(h1, h2):+.3f} (90% {lo3:+.3f} to {hi3:+.3f})")
g1 = resid(Q2, pre + [q["sd1"].to_numpy().astype(float)])
print(f"   side check, the score at the first quarter's end taken out of the second quarter too: {r(e1, g1):+.3f}")
for s0, s1 in ((2006, 2014), (2015, 2024), (2016, 2024), (2006, 2015)):
    m = (q["season"] >= s0).to_numpy() & (q["season"] <= s1).to_numpy()
    print(f"   seasons {s0}-{s1}: partial r {r(e1[m], e2[m]):+.3f}")
# what it means in points: the second quarter's EPA margin a play per unit of the first's
b = np.polyfit(e1, e2, 1)[0]
print(f"   in plain units: a first quarter 0.10 EPA a play better than expected is followed by a second quarter {0.10 * b:+.3f} better (slope {b:.3f})")

# ---------------------------------------------------------------- H160: momentum after a big turnover
dr = pb.filter(c("posteam").is_not_null() & c("fixed_drive").is_not_null()).group_by("game_id", "fixed_drive", maintain_order=True).agg(
    c("season").first(), c("week").first(), c("posteam").first(), c("defteam").first(), c("home_team").first(), c("spread_line").first(),
    t=c("game_seconds_remaining").first(), ps=c("posteam_score").first(), ds=c("defteam_score").first(), res=c("fixed_drive_result").first(),
    big_to=((c("interception").fill_null(0) + c("fumble_lost").fill_null(0)) > 0).and_(c("wpa").abs() >= 0.10).any())
dr = dr.sort("game_id", "fixed_drive").with_columns(i=pl.int_range(pl.len()).over("game_id"), n=pl.len().over("game_id"))
dr = dr.with_columns(after_big=c("big_to").shift(1).over("game_id").fill_null(False), after_punt=(c("res").shift(1).over("game_id") == "Punt").fill_null(False))
# per drive, the home side's EPA sum and plays (scrimmage)
de = sc.with_columns(s=pl.when(c("posteam") == c("home_team")).then(1.0).otherwise(-1.0)).with_columns(to=(c("interception").fill_null(0) + c("fumble_lost").fill_null(0)) > 0).group_by("game_id", "fixed_drive").agg(
    he=(c("s") * c("epa")).sum(), np_=pl.len(), hf=(c("s") * c("epa")).filter(~c("to")).sum(), nf=(~c("to")).sum())
dr = dr.join(de, on=["game_id", "fixed_drive"], how="left").with_columns(c("he").fill_null(0.0), c("np_").fill_null(0), c("hf").fill_null(0.0), c("nf").fill_null(0)).sort("game_id", "fixed_drive")
dr = dr.with_columns(
    nx_e=(c("he") + c("he").shift(-1).over("game_id") + c("he").shift(-2).over("game_id")),
    nx_n=(c("np_") + c("np_").shift(-1).over("game_id") + c("np_").shift(-2).over("game_id")),
    so_e=c("hf").cum_sum().over("game_id") - c("hf"), so_n=c("nf").cum_sum().over("game_id") - c("nf"))  # form: the game so far without its turnover plays
dr = dr.filter(c("nx_n").is_not_null() & (c("nx_n") >= 6) & c("ps").is_not_null() & c("spread_line").is_not_null() & (c("i") >= 1))
sg = pl.when(c("posteam") == c("home_team")).then(1.0).otherwise(-1.0)
dr = dr.with_columns(y=sg * c("nx_e") / c("nx_n"), form=pl.when(c("so_n") > 0).then(sg * c("so_e") / c("so_n")).otherwise(0.0),
                     spr=sg * c("spread_line"), sd=(c("ps") - c("ds")).cast(pl.Float64), tl=c("t") / 3600.0).with_columns(
    sdt=c("sd") * (1 - c("tl")), so_n2=c("so_n").cast(pl.Float64)).drop_nulls(["y", "form", "spr", "sd", "tl"]).filter(
    c("y").is_finite() & c("tl").is_finite()).sort("game_id", "fixed_drive")
rng = np.random.default_rng(SEED)
nb = int(dr["after_big"].sum())
plc = np.zeros(dr.height, bool)
plc[rng.choice(np.flatnonzero(~dr["after_big"].to_numpy()), nb, replace=False)] = True
dr = dr.with_columns(placebo=pl.Series(plc))
print(f"\n== H160: momentum (drive starts {dr.height:,}; after a big turnover {nb:,}) ==")
Y = dr["y"].to_numpy()
base = [dr[k].to_numpy().astype(float) for k in ("spr", "form", "sd", "tl", "sdt")]


def coef(j, flag):
    X = np.column_stack([np.ones(len(j))] + [v[j] for v in base] + [dr[flag].to_numpy()[j].astype(float)])
    w = dr["nx_n"].to_numpy()[j].astype(float)
    sw = np.sqrt(w)
    b, *_ = np.linalg.lstsq(X * sw[:, None], Y[j] * sw, rcond=None)
    return b[-1]


allj = np.arange(dr.height)
for flag, label in (("after_big", "after a big turnover (the gaining side)"), ("placebo", "the placebo (random drive starts)"), ("after_punt", "after a punt (contrast)")):
    lo, hi = boot_clusters(dr, lambda j, f=flag: coef(j, f))
    print(f"   {label}: {coef(allj, flag):+.4f} EPA a play over the next 3 drives (90% {lo:+.4f} to {hi:+.4f})")
raw = dr.group_by("after_big").agg(c("y").mean(), c("form").mean(), c("spr").mean())
print("   raw means (y = the side's EPA margin a play over the next 3 drives; form = in the game so far; spr = its spread):")
for row in raw.sort("after_big").iter_rows(named=True):
    print(f"      after a big turnover {row['after_big']!s:<5}: y {row['y']:+.4f}, form {row['form']:+.4f}, spread {row['spr']:+.2f}")

# ---------------------------------------------------------------- H161: halftime adjustments
h = sc.filter(c("wp").is_between(0.05, 0.95) & c("game_half").is_in(["Half1", "Half2"])).with_columns(
    team=c("posteam"), s=pl.lit(1.0))
both = pl.concat([h.select("game_id", "game_half", team=c("posteam"), e=c("epa")), h.select("game_id", "game_half", team=c("defteam"), e=-c("epa"))])
hh = both.group_by("game_id", "team", "game_half").agg(m=c("e").mean(), n=pl.len()).pivot(on="game_half", index=["game_id", "team"], values="m").drop_nulls()
hs = pb.filter(c("game_half") == "Half2").group_by("game_id").agg(
    h_sd=pl.when(c("posteam") == c("home_team")).then(c("posteam_score") - c("defteam_score")).otherwise(c("defteam_score") - c("posteam_score")).drop_nulls().first())
hh = hh.join(games.select("game_id", "season", "week", "home_team", "spread_line", "home_coach", "away_coach"), on="game_id").join(hs, on="game_id").drop_nulls(["spread_line", "h_sd"])
hh = hh.with_columns(hm=c("team") == c("home_team")).with_columns(
    sgn=pl.when(c("hm")).then(1.0).otherwise(-1.0), coach=pl.when(c("hm")).then(c("home_coach")).otherwise(c("away_coach"))).with_columns(
    d=c("Half2") - c("Half1"), sd=c("sgn") * c("h_sd"), spr=c("sgn") * c("spread_line")).sort("team", "season", "week")
hh = hh.with_columns(adj=pl.Series(resid(hh["d"].to_numpy(), [hh["sd"].to_numpy().astype(float), hh["spr"].to_numpy().astype(float), hh["Half1"].to_numpy()])))
print(f"\n== H161: halftime (team-games {hh.height:,}; second half minus first, EPA margin a play, the score, the spread and the first half taken out) ==")
print(f"   the raw edge's sd {hh['d'].std():.3f}; after the score, the spread and the first half {hh['adj'].std():.3f}")
ts = hh.group_by("team", "season").agg(v=c("adj").mean(), coach=c("coach").mode().sort().first(), n=pl.len())
s2 = ts.join(ts.select("team", c("season") - 1, v_n=c("v"), coach_n=c("coach")), on=["team", "season"]).with_columns(same=c("coach") == c("coach_n")).sort("team", "season")
od = hh.group_by("team", "season", odd=c("week") % 2 == 1).agg(v=c("adj").mean())
j = od.filter(c("odd")).join(od.filter(~c("odd")), on=["team", "season"], suffix="_e").sort("team", "season")
print(f"   split-half r (odd against even weeks): {r(j['v'], j['v_e']):+.3f}")


def boot_pairs(df):
    g = np.random.default_rng(SEED)
    a, b_ = df["v"].to_numpy(), df["v_n"].to_numpy()
    vals = [r(a[k], b_[k]) for k in (g.integers(0, len(a), len(a)) for _ in range(B))]
    return np.percentile(vals, [5, 95])


for lab, sub in (("all", s2), ("the same head coach", s2.filter(c("same"))), ("after a coach change", s2.filter(~c("same")))):
    lo, hi = boot_pairs(sub)
    print(f"   season to season, {lab} ({sub.height} pairs): r {r(sub['v'], sub['v_n']):+.3f} (90% {lo:+.3f} to {hi:+.3f})")
sm, ch = s2.filter(c("same")), s2.filter(~c("same"))
g = np.random.default_rng(SEED)
dif = []
for _ in range(B):
    a = sm[g.integers(0, sm.height, sm.height)]
    b_ = ch[g.integers(0, ch.height, ch.height)]
    dif.append(r(a["v"], a["v_n"]) - r(b_["v"], b_["v_n"]))
lo, hi = np.percentile(dif, [5, 95])
print(f"   the same coach minus a change: {r(sm['v'], sm['v_n']) - r(ch['v'], ch['v_n']):+.3f} (90% {lo:+.3f} to {hi:+.3f})")
# pays: the team's halftime edge (last 8 games) beside Elo on next game's margin
hh = hh.with_columns((c("adj").shift(1).rolling_sum(8, min_samples=1).over("team") / (c("adj").shift(1).is_not_null().cast(pl.Float64).rolling_sum(8, min_samples=1).over("team") + K)).fill_null(0.0).alias("adj8"))
pg = games.join(hh.filter(c("hm")).select("game_id", h_adj8=c("adj8")), on="game_id").join(
    hh.filter(~c("hm")).select("game_id", a_adj8=c("adj8")), on="game_id").join(tg.filter(c("home") == 1).select("game_id", "margin"), on="game_id")
pg = pg.with_columns(d_adj=c("h_adj8") - c("a_adj8")).drop_nulls("elo").filter(c("season") >= 2016).sort("game_id")


def loso(df, feats):
    s = df["season"].to_numpy()
    X = np.column_stack([np.ones(df.height)] + [df[f].to_numpy().astype(float) for f in feats])
    Y_ = df["margin"].to_numpy().astype(float)
    p = np.full(df.height, np.nan)
    for t in np.unique(s):
        bb, *_ = np.linalg.lstsq(X[s != t], Y_[s != t], rcond=None)
        p[s == t] = X[s == t] @ bb
    return (Y_ - p) ** 2


en, eb = loso(pg, ["elo", "d_adj"]), loso(pg, ["elo"])
kk = pg.select("season", "week").with_columns(i=pl.int_range(pl.len())).group_by("season", "week", maintain_order=True).agg("i")["i"].to_list()
a_ = np.array([en[i].sum() for i in kk])
b_ = np.array([eb[i].sum() for i in kk])
g = np.random.default_rng(SEED)
bs = [1 - a_[jj].sum() / b_[jj].sum() for jj in (g.integers(0, len(kk), len(kk)) for _ in range(B))]
lo, hi = np.percentile(bs, [5, 95])
print(f"   pays: the team's halftime edge (last 8) beside Elo on next game's margin (2016-2024, {pg.height:,} games): {100 * (1 - en.sum() / eb.sum()):+.2f}% (90% {100 * lo:+.2f}% to {100 * hi:+.2f}%)")
