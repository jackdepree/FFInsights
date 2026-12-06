# ruff: noqa: E501
"""I413 (N7, N8, N9): who owns a player's target share? Season-to-season carry of a receiver's or back's share of his team's
targets, split by who stayed (the starting QB, the offensive coordinator, the head coach), then an owner-change shrink on
next season's targets. Coordinators: the table's opening names (known by week 1; decision 0068). The starting QB is the QB with
the most offensive snaps for the team in the input season and again in the target season (retrospective labels, so the owner
check (a, b) is descriptive; (c) uses only what is known at 1 March: the coach and coordinator names of the NEXT season's
opening staff are set in the offseason, and the QB flag uses the QB who started the input season and is on the roster in March
(a shortcut: stayed = the same QB is the team's starter in the target season, which is known only after it: disclosed, so (c) is read as an upper bound).
Run from pcf/:  python -W ignore projects/player-opportunity/build2/i413.py > projects/player-opportunity/build2/i413.txt"""
import numpy as np
import polars as pl
from pcf.composites.player_opportunity import frame as F, model as M, season as S
from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
TEST = list(range(2019, 2025))


def qb_starters():
    out = []
    for s in range(2013, 2025):
        v = Gateway(TableSource(seasons=[s])).view(END_OF_TIME, "in_season", F.INPUTS)
        pg = v.table("player_game", seasons=[s]).filter(c("position") == "QB")
        sched = v.table("team_game", seasons=[s]).filter(c("game_type") == "REG").select("game_id").unique()
        pg = pg.filter(c("game_id").is_in(sched["game_id"].implode()))
        t = pg.group_by("team", "gsis_id").agg(sn=c("offense_snaps").fill_null(0).sum()).sort("sn", descending=True)
        out.append(t.group_by("team").agg(qb=c("gsis_id").first()).with_columns(season=pl.lit(s, pl.Int32)))
    return pl.concat(out)


def main():
    d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
    x = pl.read_parquet(F.cache_dir() / "next_frame.parquet")
    qb = qb_starters()
    co = pl.read_parquet(get_config().zone("interim") / "coordinators" / "coordinators.parquet").select("team", "hc_open", "oc_open", season=c("season").cast(pl.Int32))
    tt = d.unique(["game_id", "team"]).group_by("team", "season").agg(tt=c("team_targets").sum())
    # a player's share of his team's targets, input season (team = the one he was last on) and target season (the one he was last on then)
    st = S.season_table(d).join(tt, on=["team", "season"], how="left").with_columns(sh=c("targets") / c("tt"))
    cur = st.select("gsis_id", season=c("season") + 1, team_in="team", sh_in="sh", pos="pos", targets_in="targets")
    nxt = st.select("gsis_id", season="season", team_out="team", sh_out="sh")
    j = cur.join(nxt, on=["gsis_id", "season"]).filter((c("team_in") == c("team_out")) & c("pos").is_in(["WR", "TE", "RB"]) & (c("targets_in") >= 15))
    q_in = qb.select(team_in="team", season=c("season") + 1, qb_in="qb")
    q_out = qb.select(team_in="team", season="season", qb_out="qb")
    k_in = co.select(team_in="team", season=c("season") + 1, hc_in="hc_open", oc_in="oc_open")
    k_out = co.select(team_in="team", season="season", hc_out="hc_open", oc_out="oc_open")
    j = j.join(q_in, on=["team_in", "season"], how="left").join(q_out, on=["team_in", "season"], how="left")
    j = j.join(k_in, on=["team_in", "season"], how="left").join(k_out, on=["team_in", "season"], how="left")
    j = j.with_columns(
        qb_stay=(c("qb_in") == c("qb_out")), oc_stay=(c("oc_in") == c("oc_out")), hc_stay=(c("hc_in") == c("hc_out")),
    ).drop_nulls(["qb_stay", "oc_stay", "hc_stay"]).with_columns(play_stay=c("oc_stay") & c("hc_stay"))

    def r(df):
        a, b = df["sh_in"].to_numpy(), df["sh_out"].to_numpy()
        rr = float(np.corrcoef(a, b)[0, 1])
        rng = np.random.default_rng(413)
        boot = [np.corrcoef(a[i], b[i])[0, 1] for i in (rng.integers(0, len(a), len(a)) for _ in range(1000))]
        return rr, float(np.quantile(boot, 0.05)), float(np.quantile(boot, 0.95)), len(a)

    print(f"I413: {j.height} player-seasons that stayed on one team, 15+ targets, 2014-2024\n")
    cells = {
        "all stayers": j,
        "QB stayed": j.filter(c("qb_stay")), "QB changed": j.filter(~c("qb_stay")),
        "play-caller stayed (OC and HC)": j.filter(c("play_stay")), "play-caller changed (OC or HC)": j.filter(~c("play_stay")),
        "QB changed, play-caller stayed": j.filter(~c("qb_stay") & c("play_stay")),
        "play-caller changed, QB stayed": j.filter(c("qb_stay") & ~c("play_stay")),
        "both changed": j.filter(~c("qb_stay") & ~c("play_stay")),
    }
    R = {}
    for k, v in cells.items():
        R[k] = r(v)
        print(f"  r of target share, input season to the next, {k}: {R[k][0]:.3f} (90% {R[k][1]:.3f} to {R[k][2]:.3f}), n {R[k][3]}")
    a = R["QB changed"][0] - R["QB stayed"][0]
    b = R["play-caller changed (OC or HC)"][0] - R["play-caller stayed (OC and HC)"][0]
    print(f"\n(a) the share carries through a QB change within 0.05 of r of the stayers': difference {a:+.3f} -> {'held' if a >= -0.05 else 'failed'}")
    print(f"(b) the drop after a play-caller change ({b:+.3f}) vs after a QB change ({a:+.3f}): {'larger after the play-caller' if b < a else 'not larger'} by {abs(b - a):.3f}")
    # (c) the shrink: N1's inputs plus (changed flag x last season's rate) per owner, copies shuffle the flags within season
    flags = j.select("gsis_id", "season", chg_qb=(~c("qb_stay")).cast(pl.Float64), chg_pc=(~c("play_stay")).cast(pl.Float64))
    # for players who did not stay on one team the flag is unknown (0); the test is on all rostered rows
    xx = x.join(flags, on=["gsis_id", "season"], how="left").with_columns(c("chg_qb", "chg_pc").fill_null(0.0))
    xx = xx.with_columns(
        qb_o1_t=c("chg_qb") * c("o1_targets"), pc_o1_t=c("chg_pc") * c("o1_targets"),
        qb_o1_c=c("chg_qb") * c("o1_carries"), pc_o1_c=c("chg_pc") * c("o1_carries"),
    )
    base = {"targets": ["o1_targets", "o2_targets", "has2", "yrs", "gp1"], "carries": ["o1_carries", "o2_carries", "has2", "yrs", "gp1"]}
    ext = {"targets": base["targets"] + ["chg_qb", "chg_pc", "qb_o1_t", "pc_o1_t"], "carries": base["carries"] + ["chg_qb", "chg_pc", "qb_o1_c", "pc_o1_c"]}

    def run(fe, shuffle=(), seed=0):
        out = None
        for y in ("targets", "carries"):
            w = S.walk(xx, d, f"y_{y}", fe[y], list(range(2018, 2025)), 2017, shuffle=[s_ for s_ in shuffle if s_ in fe[y]], seed=seed)
            w = w.select("gsis_id", "season", "pos", "yrs", "team_season", f"y_{y}", pred=c("pred")).rename({"pred": f"{y}_pred"})
            out = w if out is None else out.join(w.select("gsis_id", "season", f"{y}_pred", f"y_{y}"), on=S.KEYS)
        return out.with_columns(pred=c("targets_pred") + c("carries_pred"), y_opps=c("y_targets") + c("y_carries"))

    p0, p1 = run(base), run(ext)
    rows = c("season").is_in(TEST)
    for tgt in ("targets", "opps"):
        pa = p1.with_columns(pred=c(f"{tgt}_pred")) if tgt == "targets" else p1
        pb = p0.with_columns(pred=c(f"{tgt}_pred")) if tgt == "targets" else p0
        g, lo, hi, per = S.gain(pa, pb, "y_targets" if tgt == "targets" else "y_opps", rows)
        print(f"(c) owner-change shrink, next season's {tgt}: {pct(g)} (90% {pct(lo)} to {pct(hi)}) " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items()))
    best = -9
    for sd in range(1, 20):
        pc = run(ext, shuffle=["chg_qb", "chg_pc", "qb_o1_t", "pc_o1_t", "qb_o1_c", "pc_o1_c"], seed=sd)
        best = max(best, S.gain(pc.with_columns(pred=c("targets_pred")), p0.with_columns(pred=c("targets_pred")), "y_targets", rows)[0])
    print(f"    copies' best (19), flags moved among players of the same season and position, targets: {pct(best)}")


main()
