# ruff: noqa: E501
"""N8b / I503: broken tackles, the back's or the new team's blocking? Every back who changed team 2018-2024 with
50+ carries in both seasons. The back's own rate (last season) against the team's rate from OTHER backs only
(never his own carries), and a team-blocking-only baseline (the team's yards before contact on other backs' carries).
Both a prior (the new team's others last season, known before the season) and the same-season reading (the new
team's others in his season, the explanation)."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import Gateway  # noqa: E402

c = pl.col
rng = np.random.default_rng(get_config().seed)
SRC = Gateway().source
LAST = 2024
OUT = []


def say(s=""):
    print(s)
    OUT.append(s)


pb = SRC.part("play", "pbp").filter(c("season").is_between(2018, LAST) & (c("rush_attempt") == 1) & (c("qb_scramble") == 0) & c("rusher_player_id").is_not_null()).select("game_id", "season", "posteam", pid="rusher_player_id").unique(["game_id", "pid"])
pf = SRC.part("player_game", "pfr").filter(c("season").is_between(2018, LAST)).select(pid="gsis_id", game_id="game_id", car="pfr_rush_carries", ybc="pfr_rush_rushing_yards_before_contact", bt="pfr_rush_rushing_broken_tackles").drop_nulls(["car", "bt", "ybc"]).filter(c("car") > 0)
g = pf.join(pb, on=["pid", "game_id"]).select("pid", "season", "posteam", "car", "ybc", "bt")
# back-season: his total; the team's total over all backs, so "others" = team minus him
bs = g.group_by("pid", "season", "posteam").agg(car=c("car").sum(), bt=c("bt").sum(), ybc=c("ybc").sum())
tm = bs.group_by("posteam", "season").agg(T_car=c("car").sum(), T_bt=c("bt").sum(), T_ybc=c("ybc").sum())
bs = bs.join(tm, on=["posteam", "season"]).with_columns(
    o_car=c("T_car") - c("car"), o_bt=c("T_bt") - c("bt"), o_ybc=c("T_ybc") - c("ybc")).with_columns(
    rate=c("bt") / c("car"), o_rate=pl.when(c("o_car") >= 30).then(c("o_bt") / c("o_car")).otherwise(None),
    o_blk=pl.when(c("o_car") >= 30).then(c("o_ybc") / c("o_car")).otherwise(None), blk=c("ybc") / c("car"))
# a team's rate from others (whole team less him) for the new team in season s+1 and in season s (prior), for any team
team_o = lambda s_: bs  # noqa: E731  (kept for reading)
say(f"back-seasons {bs.height}; seasons {sorted(bs['season'].unique().to_list())}")


def r(a, b):
    return float(np.corrcoef(a, b)[0, 1])


def boot(df, f, n=1000):
    idx = np.arange(df.height)
    v = [f(df[rng.choice(idx, len(idx))]) for _ in range(n)]
    return np.percentile(v, [5, 95])


rows = []
for MINC in (50, 100):
    cur = bs.filter(c("car") >= MINC).select("pid", "season", team0="posteam", rate0="rate", blk0="blk", car0="car", o_rate0="o_rate", o_blk0="o_blk")
    nxt = bs.filter(c("car") >= MINC).select("pid", season="season", team1="posteam", rate1="rate", car1="car", o_rate1="o_rate", o_blk1="o_blk", ob_n="o_bt")
    nxt = nxt.with_columns(season=c("season") - 1)
    pr = cur.join(nxt, on=["pid", "season"]).with_columns(moved=c("team0") != c("team1"))
    # the NEW team's others LAST season (prior, known before): the new team's whole-team rate in season s (all backs on it; his old team's carries are not in it)
    pri = tm.join(bs.select("posteam", "season").unique(), on=["posteam", "season"]).with_columns(t_rate=c("T_bt") / c("T_car"), t_blk=c("T_ybc") / c("T_car")).select(team1="posteam", season="season", prior_rate="t_rate", prior_blk="t_blk")
    pr = pr.join(pri, on=["team1", "season"], how="left")
    mv, st = pr.filter(c("moved")), pr.filter(~c("moved"))
    say(f"\n=== {MINC}+ carries both seasons: {pr.height} pairs; {mv.height} movers; {st.height} stayers")
    # drop movers whose new team has no others' rate (small)
    m2 = mv.drop_nulls(["o_rate1", "prior_rate", "o_blk1", "prior_blk"])
    say(f"  movers with the new team's rate from other backs known: {m2.height}")
    cols = {
        "his own rate last season": "rate0",
        "new team, other backs, same season (explains)": "o_rate1",
        "new team, all backs last season (prior)": "prior_rate",
        "blocking-only baseline: new team's others' yards before contact, same season": "o_blk1",
        "blocking-only baseline: new team's yards before contact last season": "prior_blk",
    }
    res = {}
    for lab, k in cols.items():
        f = lambda d, k=k: r(d[k].to_numpy(), d["rate1"].to_numpy())  # noqa: E731
        lo, hi = boot(m2, f)
        res[k] = (f(m2), lo, hi)
        say(f"  movers' next-season rate with {lab}: r {res[k][0]:+.3f} ({lo:+.3f} to {hi:+.3f})")
        rows.append({"min_carries": MINC, "group": "movers", "predictor": k, "n": m2.height, "r": res[k][0], "lo": lo, "hi": hi})
    for lab, k in (("same-season team part (others)", "o_rate1"), ("team prior", "prior_rate"), ("blocking baseline, same season", "o_blk1")):
        f = lambda d, k=k: r(d[k].to_numpy(), d["rate1"].to_numpy()) - r(d["rate0"].to_numpy(), d["rate1"].to_numpy())  # noqa: E731
        lo, hi = boot(m2, f)
        say(f"  gap, team's {lab} minus his own: {f(m2):+.3f} ({lo:+.3f} to {hi:+.3f})")
        rows.append({"min_carries": MINC, "group": "movers", "predictor": f"gap_{k}", "n": m2.height, "r": f(m2), "lo": lo, "hi": hi})
    # beyond both: standardized least squares of his next rate on his own and the new team's others
    Z = lambda x: (x - x.mean()) / x.std()  # noqa: E731
    def fit(d, ks):
        X = np.column_stack([np.ones(d.height)] + [Z(d[k].to_numpy()) for k in ks]); y = Z(d["rate1"].to_numpy())
        return np.linalg.lstsq(X, y, rcond=None)[0][1:]
    for ks in (["rate0", "o_rate1"], ["rate0", "prior_rate"]):
        b = fit(m2, ks)
        bs_ = np.array([fit(m2[rng.choice(m2.height, m2.height)], ks) for _ in range(1000)])
        lo, hi = np.percentile(bs_, [5, 95], axis=0)
        say(f"  both together {ks}: his own beta {b[0]:+.3f} ({lo[0]:+.3f} to {hi[0]:+.3f}); the new team's beta {b[1]:+.3f} ({lo[1]:+.3f} to {hi[1]:+.3f})")
        rows.append({"min_carries": MINC, "group": "movers", "predictor": "both:" + "+".join(ks), "n": m2.height, "r": float(b[1]), "lo": float(lo[1]), "hi": float(hi[1])})
    # stayers as the reference: does the team part (others' rate) also track a back who stays?
    s2 = st.drop_nulls(["o_rate1", "prior_rate"])
    say(f"  stayers ({s2.height}): own rate r {r(s2['rate0'].to_numpy(), s2['rate1'].to_numpy()):+.3f}; same-season others' rate r {r(s2['o_rate1'].to_numpy(), s2['rate1'].to_numpy()):+.3f}")
    # per season of the move (W13): the movers' own and the team's r by the season he moved INTO
    for s in sorted(m2["season"].unique().to_list()):
        d = m2.filter(c("season") == s)
        if d.height >= 8:
            rows.append({"min_carries": MINC, "group": f"movers_from_{s}", "predictor": "own_vs_team", "n": d.height, "r": r(d["rate0"].to_numpy(), d["rate1"].to_numpy()), "lo": r(d["o_rate1"].to_numpy(), d["rate1"].to_numpy()), "hi": np.nan})
    say("  per move (season left): own r / team's r " + ", ".join(f"{s}: {r(d['rate0'].to_numpy(), d['rate1'].to_numpy()):+.2f}/{r(d['o_rate1'].to_numpy(), d['rate1'].to_numpy()):+.2f} (n={d.height})" for s in sorted(m2["season"].unique().to_list()) if (d := m2.filter(c("season") == s)).height >= 8))
pl.DataFrame(rows).write_csv("projects/retro/batches/n8b_i503_broken_seasons.csv")
open("projects/retro/batches/n8b_i503_broken.txt", "w", encoding="utf-8").write("\n".join(OUT))
