# ruff: noqa: E501
"""Night batch N7, coaches and calls: I21, I251, I71, I88, I93. Odds and pass rules in N7.md
(commit 9351a17), written before this ran. Discovery only; every read stops at 2024.

- Team-season traits from play-by-play (regular season, runs and passes): pass rate over expected
  (nflverse `pass_oe`), shotgun, no-huddle, fourth-down go rate over expected (go less the
  season's rate for the same distance, field position and score bucket), EPA a play. Each is
  centred by season (the league's drift: shotgun rose all period) before any r.
- The head coach: the last regular-season game's coach of season t, the opening coach of t+1.
- Intervals: teams resampled (1,000 draws), I88 weeks resampled.

Run from pcf/:  python projects/retro/batches/n7.py > projects/retro/batches/n7.txt
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

from pcf.baselines.crude import yardstick as Y
from pcf.data.gateway import TableSource

sys.path.insert(0, str(Path(__file__).parent))
import n4_common as N  # noqa: E402
from n12_common import board_seasons  # noqa: E402

c = pl.col
SEASONS = list(range(2006, 2025))
TRAITS = ("proe", "shotgun", "nohuddle", "go_oe", "epa")
NAMES = {"proe": "pass rate over expected", "shotgun": "shotgun", "nohuddle": "no-huddle", "go_oe": "fourth-down go over expected", "epa": "EPA a play (efficiency)"}
ROWS: list[dict] = []
RNG = np.random.default_rng(N.SEED)
COLS = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "down", "ydstogo", "yardline_100",
        "score_differential", "qtr", "pass", "rush", "play_type", "pass_oe", "shotgun", "no_huddle", "epa",
        "air_yards", "complete_pass", "pass_attempt", "sack", "qb_kneel"]  # fmt: skip


def R(s=""):
    print(s, flush=True)


def plays() -> pl.DataFrame:
    out = []
    for s in SEASONS:
        p = TableSource(seasons=[s]).part("play", "pbp")
        p = p.select([x for x in COLS if x in p.columns]).filter(c("season_type") == "REG", c("posteam").is_not_null())
        out.append(p.with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32)))
    d = pl.concat(out, how="diagonal_relaxed")
    yb = pl.when(c("ydstogo") <= 1).then(1).when(c("ydstogo") <= 2).then(2).when(c("ydstogo") <= 5).then(5).when(c("ydstogo") <= 10).then(10).otherwise(99)
    fb = pl.when(c("yardline_100") <= 35).then(35).when(c("yardline_100") <= 50).then(50).when(c("yardline_100") <= 70).then(70).otherwise(100)
    sb = pl.when(c("score_differential") <= -9).then(-9).when(c("score_differential") < 0).then(-1).otherwise(0)
    fourth = (c("down") == 4) & c("play_type").is_in(["pass", "run", "punt", "field_goal"]) & (c("qb_kneel").fill_null(0) != 1)
    d = d.with_columns(fourth=fourth, go=c("play_type").is_in(["pass", "run"]).cast(pl.Float64), cell=pl.concat_str([yb, fb, sb], separator="_"))
    d = d.with_columns(go_oe=pl.when(c("fourth")).then(c("go") - c("go").filter(c("fourth")).mean().over("season", "cell")))
    return d


def coaches() -> tuple[pl.DataFrame, pl.DataFrame]:
    src = TableSource(seasons=SEASONS)
    s = src.part("team_game", "schedule").select("game_id", "team", "season", "week", "game_type")
    p = src.part("team_game", "pregame").select("game_id", "team", "qb_id", "coach")
    x = s.join(p, on=["game_id", "team"]).filter(c("game_type") == "REG").sort("team", "season", "week")
    ts = x.group_by("team", "season").agg(open_coach=c("coach").drop_nulls().first(), last_coach=c("coach").drop_nulls().last(),
                                          main_qb=c("qb_id").drop_nulls().mode().first())  # fmt: skip
    x = x.with_columns(game_no=c("week").rank("ordinal").over("team", "season"))
    return ts.with_columns(c("season").cast(pl.Int32)), x.with_columns(c("season").cast(pl.Int32))


def team_traits(d: pl.DataFrame) -> pl.DataFrame:
    rp = d.filter((c("pass") == 1) | (c("rush") == 1))
    a = rp.group_by("posteam", "season").agg(proe=c("pass_oe").mean(), shotgun=c("shotgun").mean(), nohuddle=c("no_huddle").mean(), epa=c("epa").mean())
    g = d.filter(c("fourth")).group_by("posteam", "season").agg(go_oe=c("go_oe").mean(), n4=pl.len())
    t = a.join(g, on=["posteam", "season"], how="left").rename({"posteam": "team"})
    return t.with_columns([(c(x) - c(x).mean().over("season")).alias(x) for x in TRAITS])


def boot_r(df: pl.DataFrame, a: str, b: str, group: str = "team", draws: int = N.DRAWS) -> tuple[float, float, float]:
    x, y, gid = df[a].to_numpy(), df[b].to_numpy(), df[group].to_numpy()
    ok = np.isfinite(x) & np.isfinite(y)
    x, y, gid = x[ok], y[ok], gid[ok]
    u, inv = np.unique(gid, return_inverse=True)
    idx_by = [np.flatnonzero(inv == k) for k in range(len(u))]
    r0 = float(np.corrcoef(x, y)[0, 1])
    bs = []
    for _ in range(draws):
        ix = np.concatenate([idx_by[k] for k in RNG.integers(0, len(u), len(u))])
        bs.append(np.corrcoef(x[ix], y[ix])[0, 1])
    return r0, float(np.nanquantile(bs, 0.05)), float(np.nanquantile(bs, 0.95))


def boot_gap(p: pl.DataFrame, a: str, b: str, flag: str, draws: int = N.DRAWS) -> tuple[float, float, float]:
    """r(stayers) - r(changers), teams resampled (both groups from the same team draw)."""
    x, y, f, gid = p[a].to_numpy(), p[b].to_numpy(), p[flag].to_numpy().astype(bool), p["team"].to_numpy()
    ok = np.isfinite(x) & np.isfinite(y)
    x, y, f, gid = x[ok], y[ok], f[ok], gid[ok]
    u, inv = np.unique(gid, return_inverse=True)
    idx_by = [np.flatnonzero(inv == k) for k in range(len(u))]

    def gap(ix):
        s, ch = ix[f[ix]], ix[~f[ix]]
        return np.corrcoef(x[s], y[s])[0, 1] - np.corrcoef(x[ch], y[ch])[0, 1]

    g0 = float(gap(np.arange(len(x))))
    bs = [gap(np.concatenate([idx_by[k] for k in RNG.integers(0, len(u), len(u))])) for _ in range(draws)]
    return g0, float(np.nanquantile(bs, 0.05)), float(np.nanquantile(bs, 0.95))


def i21(tt: pl.DataFrame, ts: pl.DataFrame) -> None:
    R("== I21: stayers for coaches. Team-season pairs (t, t+1), 2006-2024, the main QB kept: head coach kept against changed")
    a = tt.join(ts, on=["team", "season"])
    b = a.select("team", (c("season") - 1).alias("season"), *[c(x).alias(f"{x}_n") for x in TRAITS], c("open_coach").alias("coach_n"), c("main_qb").alias("qb_n"))
    p = a.join(b, on=["team", "season"]).filter(c("main_qb") == c("qb_n")).with_columns(stay=c("last_coach") == c("coach_n"))
    R(f"  pairs with the main QB kept: {p.height} ({int(p['stay'].sum())} coach kept, {int((~p['stay']).sum())} coach changed)")
    for x in TRAITS:
        rs = boot_r(p.filter(c("stay")), x, f"{x}_n")
        rc = boot_r(p.filter(~c("stay")), x, f"{x}_n")
        g = boot_gap(p, x, f"{x}_n", "stay")
        R(f"  {NAMES[x]:30s} stayers r {rs[0]:+.2f} ({rs[1]:+.2f} to {rs[2]:+.2f}); changers {rc[0]:+.2f} ({rc[1]:+.2f} to {rc[2]:+.2f}); drop {g[0]:+.2f} (90% {g[1]:+.2f} to {g[2]:+.2f}) {'CLEARS' if g[1] > 0 else 'tie'}")
        ROWS.append({"idea": "I21", "form": x, "season": 0, "stay_r": rs[0], "change_r": rc[0], "drop": g[0], "lo": g[1], "hi": g[2]})
    # the movers design: a coach's last season at his old team against his first at the new one
    cs = ts.select("team", "season", coach="open_coach").drop_nulls().join(tt, on=["team", "season"])
    stints = cs.sort("season").with_columns(stint=(c("team") != c("team").shift(1).over("coach")).cum_sum().over("coach"))
    last = stints.group_by("coach", "stint").agg(c("team").last(), c("season").last(), *[c(x).last() for x in TRAITS])
    first = stints.group_by("coach", "stint").agg(c("team").first(), c("season").first(), *[c(x).first() for x in TRAITS])
    mv = last.join(first.with_columns(c("stint") - 1), on=["coach", "stint"], suffix="_n").filter(c("team") != c("team_n"))
    R(f"  the movers design: {mv.height} head coaches who moved teams (last season at the old team, first at the new):")
    for x in TRAITS:
        rm = boot_r(mv.rename({"coach": "grp"}), x, f"{x}_n", group="grp")
        R(f"    {NAMES[x]:30s} movers r {rm[0]:+.2f} ({rm[1]:+.2f} to {rm[2]:+.2f})")
        ROWS.append({"idea": "I21", "form": f"{x} coach movers", "season": 0, "stay_r": rm[0], "lo": rm[1], "hi": rm[2]})


def i251(d: pl.DataFrame, ts: pl.DataFrame, games: pl.DataFrame) -> None:
    R("\n== I251 (the CEO's read): a defense's faced tendency, last 8 games of t against the first 8 of t+1, head coach kept against changed")
    rp = d.filter((c("pass") == 1) | (c("rush") == 1))
    rp = rp.with_columns(pr=c("pass_oe") - c("pass_oe").mean().over("posteam", "season"), sg=c("shotgun") - c("shotgun").mean().over("posteam", "season"))
    dg = rp.group_by("game_id", "defteam", "season").agg(pr=c("pr").mean(), sg=c("sg").mean()).rename({"defteam": "team"})
    dg = dg.join(games.select("game_id", "team", "game_no", "week"), on=["game_id", "team"])
    n = dg.group_by("team", "season").agg(n=pl.len())
    dg = dg.join(n, on=["team", "season"])
    late = dg.filter(c("game_no") > c("n") - 8).group_by("team", "season").agg(pr_l=c("pr").mean(), sg_l=c("sg").mean())
    early = dg.filter(c("game_no") <= 8).group_by("team", "season").agg(pr_e=c("pr").mean(), sg_e=c("sg").mean()).with_columns(c("season") - 1)
    p = late.join(early, on=["team", "season"]).join(ts.select("team", "season", "last_coach"), on=["team", "season"])
    p = p.join(ts.select("team", (c("season") - 1).alias("season"), c("open_coach").alias("coach_n")), on=["team", "season"])
    p = p.filter(c("season") + 1 >= 2010).with_columns(stay=c("last_coach") == c("coach_n"))
    R(f"  pairs (targets 2010-2024): {p.height} ({int(p['stay'].sum())} coach kept, {int((~p['stay']).sum())} changed)")
    for x, lab in (("pr", "faced pass rate over expected, the defense's part"), ("sg", "faced shotgun, the defense's part")):
        rs = boot_r(p.filter(c("stay")), f"{x}_l", f"{x}_e")
        rc = boot_r(p.filter(~c("stay")), f"{x}_l", f"{x}_e")
        g = boot_gap(p, f"{x}_l", f"{x}_e", "stay")
        R(f"  {lab}: stayers r {rs[0]:+.2f} ({rs[1]:+.2f} to {rs[2]:+.2f}); changers {rc[0]:+.2f} ({rc[1]:+.2f} to {rc[2]:+.2f}); gap {g[0]:+.2f} (90% {g[1]:+.2f} to {g[2]:+.2f})")
        ROWS.append({"idea": "I251", "form": x, "season": 0, "stay_r": rs[0], "change_r": rc[0], "drop": g[0], "lo": g[1], "hi": g[2]})


CALLS = ("def_box_oe", "def_blitz_rate_oe", "def_rushers_oe", "def_man_rate_oe", "def_two_high_rate_oe")


def i71() -> None:
    R("\n== I71: a defense's calls over the usual as a scheme trait (schemes-v2's charted table, 2016-2024)")
    ch = TableSource(seasons=range(2016, 2025)).part("team_season", "charted").select("team", c("season").cast(pl.Int32), *CALLS)
    p = ch.join(ch.with_columns(c("season") - 1), on=["team", "season"], suffix="_n")
    for x in CALLS:
        r = boot_r(p, x, f"{x}_n")
        R(f"  {x}: season to season r {r[0]:+.2f} ({r[1]:+.2f} to {r[2]:+.2f}), {p.drop_nulls([x, x + '_n']).height} pairs")
        ROWS.append({"idea": "I71", "form": f"{x} season r", "season": 0, "stay_r": r[0], "lo": r[1], "hi": r[2]})
    board = Y.load_board("team", "next")
    src = TableSource(seasons=range(2016, 2025))
    opp = src.part("team_game", "schedule").select("game_id", "team", "opponent")
    last = ch.with_columns(c("season") + 1).rename({x: f"i71_{x}" for x in CALLS})
    f = board.features.select(*board.keys, "season").join(opp, on=["game_id", "team"]).join(last.rename({"team": "opponent"}), on=["opponent", "season"], how="left")
    f = f.select(*board.keys, *[f"i71_{x}" for x in CALLS])
    cover = f.drop_nulls("i71_def_box_oe").height / f.height
    r = Y.score_input(board, f, "I71 opponent's calls", fill=0.0, beside=("schemes",), copies=19, seed=2026)
    a = Y.score_input(board, f, "I71 crude alone", fill=0.0)
    early = dataclasses.replace(board, test=[st.index for st in board.steps if st.season == 2018], preds={})
    e = Y.score_input(early, f, "I71 2018", fill=0.0, beside=("schemes",))
    R(f"  the team board (yards gained, next game; the opponent defense's last-season calls; {100 * cover:.0f}% of rows have them): beside schemes {N.pct(r['alone'])} (90% {N.pct(r['alone_lo'])} to {N.pct(r['alone_hi'])}); copies' best {N.pct(r['copies_max'])}; counts {r['counts']}")
    R(f"    crude alone {N.pct(a['alone'])} (90% {N.pct(a['alone_lo'])} to {N.pct(a['alone_hi'])}); 2018 beside schemes {N.pct(e['alone'])} ({N.pct(e['alone_lo'])} to {N.pct(e['alone_hi'])})")
    bs = board_seasons(board, f, fill=0.0, beside=("schemes",))
    R("    by season: " + ", ".join(f"{s} {N.pct(v)}" for s, v in bs.items()))
    for s, v in bs.items():
        ROWS.append({"idea": "I71", "form": "team board beside schemes", "season": s, "gain_pct": 100 * v})


def i88(d: pl.DataFrame, ts: pl.DataFrame, games: pl.DataFrame, tt: pl.DataFrame) -> None:
    R("\n== I88: weeks 1-4 aggressiveness (less the coach's habit) against team-efficiency's offense miss on game 5 (next 3)")
    gw = N.gateway()
    off = N.history("team-efficiency", "off_next3_ridge", gw)
    g5 = games.filter(c("game_no") == 5).select("game_id", "team")
    early = games.filter(c("game_no") <= 4).select("game_id", "team", "season")
    rp = d.filter((c("pass") == 1) | (c("rush") == 1)).join(early, left_on=["game_id", "posteam"], right_on=["game_id", "team"])
    a = rp.group_by("posteam", "season").agg(proe14=c("pass_oe").mean())
    f4 = d.filter(c("fourth")).join(early, left_on=["game_id", "posteam"], right_on=["game_id", "team"]).group_by("posteam", "season").agg(go14=c("go_oe").mean(), n4_14=pl.len())
    a = a.join(f4, on=["posteam", "season"], how="left").rename({"posteam": "team"})
    # the coach's habit: his earlier seasons as a head coach (any team), season-centred
    cs = ts.select("team", "season", coach="open_coach").join(tt.select("team", "season", "proe", "go_oe"), on=["team", "season"])
    hab = []
    for s in sorted(a["season"].unique().to_list()):
        h = cs.filter(c("season") < s).group_by("coach").agg(h_proe=c("proe").mean(), h_go=c("go_oe").mean())
        hab.append(cs.filter(c("season") == s).select("team", "season", "coach").join(h, on="coach", how="left"))
    hab = pl.concat(hab)
    # the season's own early rates centred by the league's early rates
    a = a.with_columns(proe14=c("proe14") - c("proe14").mean().over("season"), go14=(c("go14") - c("go14").mean().over("season")).fill_null(0.0))
    x = off.join(g5, on=["game_id", "team"]).join(a, on=["team", "season"], how="left").join(hab, on=["team", "season"], how="left")
    x = x.with_columns(x1=c("proe14") - c("h_proe").fill_null(0.0), x2=c("go14") - c("h_go").fill_null(0.0)).drop_nulls(["x1", "x2"])
    R(f"  rows (a team's 5th game, 2016-2024): {x.height}; with a coach habit {int(x['h_proe'].is_not_null().sum())}; r(miss, early pass over expected less habit) {np.corrcoef(x['x1'], x['miss'])[0, 1]:+.3f}, r(miss, early go less habit) {np.corrcoef(x['x2'], x['miss'])[0, 1]:+.3f}")
    out = []
    for T in range(2017, 2025):
        e = x.filter(c("season") < T)
        X = e.select("x1", "x2").to_numpy()
        b = np.linalg.lstsq(X, e["miss"].to_numpy(), rcond=None)[0]
        out.append(x.filter(c("season") == T).with_columns(adj=c("mean") + b[0] * c("x1") + b[1] * c("x2"), b1=pl.lit(b[0]), b2=pl.lit(b[1])))
    z = pl.concat(out)
    g = N.gain(((z["adj"] - z["y"]) ** 2).to_numpy(), ((z["mean"] - z["y"]) ** 2).to_numpy(), N.wkey(z))
    per = N.per_season(z, "adj", "mean")
    R(f"  slopes: pass over expected {z['b1'].min():+.3f} to {z['b1'].max():+.3f}; go {z['b2'].min():+.3f} to {z['b2'].max():+.3f} (EPA a play per unit)")
    R(f"  2017-2024, {z.height} rows: {N.pct(g[0])} (90% {N.pct(g[1])} to {N.pct(g[2])}) {'CLEARS' if g[1] > 0 else 'tie' if g[2] > 0 else 'worse'}; by season [{N.seasons_txt(per)}]")
    for s, v in per.items():
        ROWS.append({"idea": "I88", "form": "game 5 miss", "season": s, "gain_pct": 100 * v, "lo": 100 * g[1], "hi": 100 * g[2]})


def i93(d: pl.DataFrame) -> None:
    R("\n== I93: propensity for play action (FTN, 2022-2024 pass attempts)")
    ftn = TableSource(seasons=[2022, 2023, 2024]).part("play", "ftn").select("game_id", "play_id", "is_play_action")
    p = d.filter(c("season") >= 2022, c("pass_attempt") == 1, c("sack") != 1).join(ftn, on=["game_id", "play_id"], how="inner")
    p = p.drop_nulls(["is_play_action", "down", "ydstogo", "yardline_100", "score_differential", "qtr", "shotgun"])
    p = p.with_columns(pa=c("is_play_action").cast(pl.Float64))
    p = p.with_columns(team_pa=c("pa").mean().over("posteam", "season"))
    def X(df, team: bool):
        cols = [df["ydstogo"].clip(0, 20), df["yardline_100"], df["score_differential"].clip(-21, 21), df["shotgun"]]
        cols += [(df["down"] == k).cast(pl.Float64) for k in (2, 3, 4)] + [(df["qtr"] == k).cast(pl.Float64) for k in (2, 3, 4, 5)]
        if team:
            cols.append(df["team_pa"])
        return np.column_stack([np.asarray(v, float) for v in cols])

    lr = LogisticRegression(max_iter=2000).fit(X(p, True), p["pa"].to_numpy())
    ps = np.clip(lr.predict_proba(X(p, True))[:, 1], 0.02, 0.98)
    t = p["pa"].to_numpy().astype(bool)
    w = np.where(t, 1 / ps, 1 / (1 - ps))
    key = N.wkey(p)
    u, inv = np.unique(key, return_inverse=True)
    R(f"  {p.height:,} attempts, play action {100 * t.mean():.1f}%; propensity range {ps.min():.2f}-{ps.max():.2f}")
    for out, lab in (("air_yards", "air yards"), ("complete_pass", "completion")):
        y = p[out].to_numpy().astype(float)
        ok = np.isfinite(y)

        def eff(ix):
            ix = ix[ok[ix]]
            tt, yy, ww = t[ix], y[ix], w[ix]
            plain = yy[tt].mean() - yy[~tt].mean()
            ipw = np.average(yy[tt], weights=ww[tt]) - np.average(yy[~tt], weights=ww[~tt])
            return plain, ipw

        p0, i0 = eff(np.arange(len(y)))
        bs = []
        idx_by = [np.flatnonzero(inv == k) for k in range(len(u))]
        for _ in range(N.DRAWS):
            ix = np.concatenate([idx_by[k] for k in RNG.integers(0, len(u), len(u))])
            a, b = eff(ix)
            bs.append((a, b, 1 - b / a))
        bs = np.array(bs)
        R(f"  {lab}: plain {p0:+.3f} ({np.quantile(bs[:, 0], 0.05):+.3f} to {np.quantile(bs[:, 0], 0.95):+.3f}); propensity-weighted {i0:+.3f} ({np.quantile(bs[:, 1], 0.05):+.3f} to {np.quantile(bs[:, 1], 0.95):+.3f}); shrink {100 * (1 - i0 / p0):+.0f}% (90% {100 * np.quantile(bs[:, 2], 0.05):+.0f}% to {100 * np.quantile(bs[:, 2], 0.95):+.0f}%)")
        ROWS.append({"idea": "I93", "form": f"{out} shrink", "season": 0, "drop": 1 - i0 / p0, "lo": float(np.quantile(bs[:, 2], 0.05)), "hi": float(np.quantile(bs[:, 2], 0.95))})
    # (2) play action over expected (no team term), season to season
    lr2 = LogisticRegression(max_iter=2000).fit(X(p, False), p["pa"].to_numpy())
    p = p.with_columns(pa_oe=p["pa"] - lr2.predict_proba(X(p, False))[:, 1])
    ts = p.group_by("posteam", "season").agg(pa_oe=c("pa_oe").mean()).rename({"posteam": "team"})
    pr = ts.join(ts.with_columns(c("season") - 1), on=["team", "season"], suffix="_n")
    r = boot_r(pr, "pa_oe", "pa_oe_n")
    R(f"  (2) a team's play action over expected, season to season (2022→2023, 2023→2024; {pr.height} pairs): r {r[0]:+.2f} ({r[1]:+.2f} to {r[2]:+.2f})")
    ROWS.append({"idea": "I93", "form": "play action over expected season r", "season": 0, "stay_r": r[0], "lo": r[1], "hi": r[2]})


def main() -> None:
    d = plays()
    ts, games = coaches()
    tt = team_traits(d)
    i21(tt, ts)
    i251(d, ts, games)
    i71()
    i88(d, ts, games, tt)
    i93(d)
    pl.DataFrame(ROWS, infer_schema_length=None).write_csv(N.OUT / "n7_seasons.csv")


if __name__ == "__main__":
    main()
