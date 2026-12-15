# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's sixth look, S (2026-12-14): in-game knockouts (H247, the CEO 25%). A regular who leaves before the 4th
quarter: his unit's EPA a play after against before (each play's EPA less its expectation from win probability,
score and clock, fit on earlier seasons), per point of his predicted loss a play (last season's VOE credited
rate, his minus the backups who came in). Placebo: the same split time in his full games. Compared with the
fifth look's missed-game injury net slope. Pass rule committed in 90b107d.
Technical calls added before this ran (not in 90b107d): win probability at his last play between 0.1 and 0.9,
so starters pulled in blowouts aren't counted; linemen left out (VOE credits them nothing); the missed-game
slope's interval taken as normal and independent (its resamples weren't saved).
Run from pcf/:  python -u projects/war/explore/sixth_look_s.py > projects/war/explore/sixth_look_s.txt
"""

from pcf.core.seal import seal

seal()

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
from sklearn.linear_model import LinearRegression

from common import c, ci, load, out, war_v0

rng = np.random.default_rng(20261217)
pbp, plays, on = load()
W, _ = war_v0(plays, on)

# each play's EPA over its expectation from the game state (earlier seasons; 2016 on itself)
GS = ["wp", "score_differential", "game_seconds_remaining"]
Xg = plays.select([c(k).cast(pl.Float64).fill_null(0.5 if k == "wp" else 0) for k in GS]).to_numpy(); yg = plays["epa"].to_numpy(); sg = plays["season"].to_numpy(); ex = np.zeros(len(yg))
for s in range(2016, 2025):
    tr = sg < s if s > 2016 else sg == 2016
    ex[sg == s] = LinearRegression().fit(Xg[tr], yg[tr]).predict(Xg[sg == s])
PL = plays.select("row", "game_id", "play_id", "season", "week", "posteam", "defteam", "wp", "game_seconds_remaining").with_columns(aoe=pl.Series(yg - ex))
U = pl.concat([PL.select("row", "game_id", "play_id", "season", "week", "wp", "game_seconds_remaining", "aoe", team="posteam").with_columns(side=pl.lit("o"), val=c("aoe")),
               PL.select("row", "game_id", "play_id", "season", "week", "wp", "game_seconds_remaining", "aoe", team="defteam").with_columns(side=pl.lit("d"), val=-c("aoe"), wp=1 - c("wp"))])
U = U.sort("game_id", "team", "side", "play_id").with_columns(k=c("play_id").rank("ordinal").over("game_id", "team", "side"), N=pl.len().over("game_id", "team", "side"))

# each player-game: his last play's position in the unit's plays, his share before it
pg = on.join(U.select("row", "side", "k", "N", "wp", "game_seconds_remaining"), on=["row", "side"])
pg = pg.group_by("pid", "side", "season", "week", "game_id", "team", "grp").agg(n=pl.len(), last=c("k").max(), N=c("N").first(),
                                                                               wp_l=c("wp").sort_by("k").last(), gsr_l=c("game_seconds_remaining").sort_by("k").last())
pg = pg.with_columns(sh_b=c("n") / c("last"), after=c("N") - c("last"), sh=c("n") / c("N")).sort("pid", "side", "season", "week")
pg = pg.with_columns(prior=c("sh").shift(1).rolling_mean(3).over("pid", "side", "season"), ng=c("sh").shift(1).cum_count().over("pid", "side", "season"))
reg = (c("ng") >= 3) & (c("prior") >= 0.6) & (c("season") >= 2017) & (c("grp") != "OL") & c("grp").is_not_null()
LEAVE = pg.filter(reg & (c("sh_b") >= 0.6) & (c("last") >= 15) & (c("after") >= 10) & (c("gsr_l") > 900) & c("wp_l").is_between(0.1, 0.9))
FULL = pg.filter(reg & (c("sh") >= 0.6) & (c("after") <= 2))
out("== S: in-game knockouts (H247) ==")
out(f"  regulars who left before the 4th quarter with the game in doubt, 2017-2024: {LEAVE.height:,}; by group: " + "; ".join(f"{q['grp']} {q['len']}" for q in LEAVE.group_by("grp").len().sort("grp").iter_rows(named=True)))

# predicted loss a play: last season's credited rate, his minus the backups' who came in (share after 0.5+, before under 0.3)
Vp = W.select("pid", "side", season=c("season") + 1, r=c("rate_own"))
rep = W.filter(c("plays").is_between(100, 400)).group_by("season", "grp").agg(rep=c("rate_own").quantile(0.25)).with_columns(season=c("season") + 1)


def split_stats(E, fake):
    """For each event (pid, game, split k): unit's value a play before and after the split, and the backups' rate."""
    ev = E.select("pid", "side", "season", "game_id", "team", "grp", "K").with_row_index("eid")
    u = U.join(ev.select("eid", "game_id", "team", "side", "K"), on=["game_id", "team", "side"]).with_columns(aft=c("k") > c("K"))
    du = u.group_by("eid").agg(b=c("val").filter(~c("aft")).mean(), a=c("val").filter(c("aft")).mean(), nb=(~c("aft")).sum(), na=c("aft").sum())
    # backups: same group teammates on the field after the split, rarely before
    oo = on.join(U.select("row", "side", "k"), on=["row", "side"]).join(ev.select("eid", "game_id", "team", "side", "grp", "K", me="pid"), on=["game_id", "team", "side", "grp"])
    oo = oo.filter(c("pid") != c("me")).with_columns(aft=c("k") > c("K"))
    bk = oo.group_by("eid", "pid", "side", "season").agg(na_=c("aft").sum(), nb_=(~c("aft")).sum()).join(du.select("eid", "nb", "na"), on="eid")
    bk = bk.filter((c("na_") / c("na") >= 0.5) & (c("nb_") / c("nb") < 0.3)).join(Vp, on=["pid", "side", "season"], how="left").group_by("eid").agg(rb=c("r").mean())
    ev = ev.join(du, on="eid").join(bk, on="eid", how="left").join(Vp, on=["pid", "side", "season"], how="left").join(rep, on=["season", "grp"], how="left")
    ev = ev.with_columns(r=c("r").fill_null(c("rep")), rb=c("rb").fill_null(c("rep")), drop=c("b") - c("a")).with_columns(pred=c("r") - c("rb"))
    return ev.filter(c("drop").is_not_null() & c("pred").is_not_null())


real = split_stats(LEAVE.with_columns(K=c("last")), False)
# placebo: each event's player, his full games that season, split at the same share of the unit's plays
fk = LEAVE.select("pid", "side", "season", fr=c("last") / c("N")).join(FULL.select("pid", "side", "season", "game_id", "team", "grp", "N"), on=["pid", "side", "season"])
fk = fk.with_columns(K=(c("fr") * c("N")).round().cast(pl.Int64)).unique(["pid", "side", "game_id"])
fake = split_stats(fk, True)
out(f"  events with a predicted loss: real {real.height:,}, placebo splits {fake.height:,}; predicted loss a play, mean {real['pred'].mean():+.4f} EPA; backups found {(real['rb'] != real['rep']).mean():.0%}")


def slope(ev, nb=1000):
    x, y, g = ev["pred"].to_numpy(), ev["drop"].to_numpy(), ev["game_id"].to_numpy()
    f = lambda kk: np.polyfit(x[kk], y[kk], 1)[0]
    ug, inv = np.unique(g, return_inverse=True); order = np.argsort(inv); bnd = np.searchsorted(inv[order], np.arange(len(ug) + 1))
    bs = [f(np.concatenate([order[bnd[q]:bnd[q + 1]] for q in rng.integers(0, len(ug), len(ug))])) for _ in range(nb)]
    return f(np.arange(len(x))), np.array(bs), float(y.mean())


b_r, bs_r, m_r = slope(real); b_f, bs_f, m_f = slope(fake)
net = b_r - b_f; nd = bs_r - bs_f
out(f"  the unit's drop a play after he leaves: mean {m_r:+.4f} EPA (placebo splits {m_f:+.4f})")
out(f"  points lost per point predicted: real {b_r:+.2f} ({ci(bs_r)[0]:+.2f} to {ci(bs_r)[1]:+.2f}), placebo {b_f:+.2f} ({ci(bs_f)[0]:+.2f} to {ci(bs_f)[1]:+.2f}); net {net:+.2f} ({ci(nd)[0]:+.2f} to {ci(nd)[1]:+.2f})")
mg = 0.07; mg_sd = (0.27 + 0.09) / 3.29
dd = nd - rng.normal(mg, mg_sd, len(nd))
out(f"  against missed games (the fifth look's injuries, net +0.07, 90% -0.09 to +0.27): difference {net - mg:+.2f} (90% {ci(dd)[0]:+.2f} to {ci(dd)[1]:+.2f}) -> H247 {'holds' if ci(dd)[0] > 0 else 'fails'}")
out("  by group (net, unscored): " + "; ".join(f"{gg} ({real.filter(c('grp') == gg).height}) {slope(real.filter(c('grp') == gg), 200)[0] - slope(fake.filter(c('grp') == gg), 200)[0]:+.2f}" for gg in ["QB", "RB", "WR", "TE", "DL", "LB", "DB"] if real.filter(c("grp") == gg).height >= 30 and fake.filter(c("grp") == gg).height >= 30))
out(f"  QB only, unit's drop when the starter leaves: {real.filter(c('grp') == 'QB')['drop'].mean():+.3f} EPA a play ({real.filter(c('grp') == 'QB').height} events); placebo {fake.filter(c('grp') == 'QB')['drop'].mean():+.3f}")
# W37: plant a drop of 1.0 x predicted loss on the real events and see the slope move by 1
pl_ = real.with_columns(drop=c("drop") + c("pred"))
out(f"  W37: planting a drop of exactly the predicted loss moves the slope by {slope(pl_, 200)[0] - b_r:+.2f} (should be +1.00); predicted loss shuffled across events: {slope(real.with_columns(pred=c('pred').shuffle(seed=3)), 200)[0]:+.2f} (should be about 0)")
