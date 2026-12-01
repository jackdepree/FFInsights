# ruff: noqa: E501
"""Night batch N4, the team rows: I41, I54, I56, I85, I148 on the saved walk-forward histories
(2016-2024; shifts fit on the earlier seasons from 2016, tested 2017-2024). Odds and pass rules in
N4.md (commit 81d5e9e), written before this ran. Discovery only.

- I41: team-efficiency's defense (next 3, ridge), a new head coach's games 1-4 of his first season:
  a walk-forward shift; and the miss regressed on the flag beside last season's defense level
  (is it extremes regressing?).
- I54: team-efficiency's offense (next 3), games 1-4 after an in-season change of starter: (a) a
  walk-forward flat shift; (b) qb-talent v2's next-game forecast of the new starter less the old
  starter's last forecast, times a slope fit walk-forward (no intercept). The gap (mean miss) on
  those rows before and after.
- I56: pace's runs and dropbacks (`_full`), the first game after a bye: a walk-forward shift.
- I85: Elo's margin and team-efficiency's offense 80% ranges on games 1-4 after an in-season QB
  change: coverage there against other rows; a widening factor for those rows, fit walk-forward to
  80% coverage on earlier seasons, scored by the range score (mean pinball over q10, q50, q90).
- I148: retro 4's alarm (fast traits' two-game shift, top 5%), outside known changes: the offense
  and defense forecasts moved toward the team's last 2 games' EPA a play, weight fit walk-forward.

Run from pcf/:  python projects/retro/batches/n4_team.py > projects/retro/batches/n4_team.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n4_common as N  # noqa: E402

c = pl.col
ROWS: list[dict] = []
QBT = "cfa68589a8f64f238f565524d81c34f5"


def score(d: pl.DataFrame, flag: str, R, label: str, idea: str) -> tuple:
    f = d.filter(c(flag))
    ea, eb = ((f["adj"] - f["y"]) ** 2).to_numpy(), ((f["mean"] - f["y"]) ** 2).to_numpy()
    g = N.gain(ea, eb, N.wkey(f))
    ga = N.gain(((d["adj"] - d["y"]) ** 2).to_numpy(), ((d["mean"] - d["y"]) ** 2).to_numpy(), N.wkey(d))
    m0, m1 = N.mean_ci(f["miss"].to_numpy(), N.wkey(f)), N.mean_ci((f["y"] - f["adj"]).to_numpy(), N.wkey(f))
    per = N.per_season(f, "adj", "mean")
    clears = g[1] > 0 and ga[0] >= 0
    R(f"  {label}: flagged rows {f.height:,}: {N.pct(g[0])} (90% {N.pct(g[1])} to {N.pct(g[2])}); all rows {N.pct(ga[0])} ({N.pct(ga[1])} to {N.pct(ga[2])}); clears {clears}")
    R(f"      mean miss on them {m0[0]:+.4f} ({m0[1]:+.4f} to {m0[2]:+.4f}) -> {m1[0]:+.4f} ({m1[1]:+.4f} to {m1[2]:+.4f}); by season [{N.seasons_txt(per)}]")
    for s, v in per.items():
        ROWS.append({"idea": idea, "form": label, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2], "all_rows_pct": 100 * ga[0], "clears": clears})
    return g, ga, clears


def pinball(q: np.ndarray, y: np.ndarray) -> np.ndarray:
    t = np.array([0.1, 0.5, 0.9])[None, :]
    dd = y[:, None] - q
    return np.mean(np.maximum(t * dd, (t - 1) * dd), axis=1)


def ranges(d: pl.DataFrame, flag: str, R, label: str) -> None:
    """Coverage on flagged rows against the rest; a walk-forward widening of flagged rows."""
    cov = d.with_columns(inside=((c("y") >= c("q10")) & (c("y") <= c("q90"))).cast(pl.Float64))
    a, b = cov.filter(c(flag)), cov.filter(~c(flag))
    ma = N.mean_ci(a["inside"].to_numpy(), N.wkey(a))
    R(f"  {label}: 80% range coverage on flagged rows {100 * ma[0]:.1f}% (90% {100 * ma[1]:.1f} to {100 * ma[2]:.1f}; {a.height:,} rows), other rows {100 * b['inside'].mean():.1f}%")
    out = []
    for T in sorted(d["season"].unique().to_list()):
        if T < 2017:
            continue
        e = cov.filter(c(flag) & (c("season") < T))
        best, s_best = 9.0, 1.0
        for s in np.arange(1.0, 2.51, 0.05):
            lo = e["q50"] - s * (e["q50"] - e["q10"])
            hi = e["q50"] + s * (e["q90"] - e["q50"])
            gap = abs(float(((e["y"] >= lo) & (e["y"] <= hi)).mean()) - 0.8)
            if gap < best - 1e-9:
                best, s_best = gap, float(s)
        out.append(cov.filter(c(flag) & (c("season") == T)).with_columns(sc=pl.lit(s_best)))
    t = pl.concat(out)
    q0 = t.select("q10", "q50", "q90").to_numpy()
    q1 = np.column_stack([t["q50"] - t["sc"] * (t["q50"] - t["q10"]), t["q50"], t["q50"] + t["sc"] * (t["q90"] - t["q50"])])
    y = t["y"].to_numpy()
    g = N.gain(pinball(q1, y), pinball(q0, y), N.wkey(t))
    cov1 = float(((y >= q1[:, 0]) & (y <= q1[:, 2])).mean())
    R(f"      widened (factor {t['sc'].min():.2f}-{t['sc'].max():.2f}, fit walk-forward), 2017-2024: coverage {100 * t['inside'].mean():.1f}% -> {100 * cov1:.1f}%; range score {N.pct(g[0])} (90% {N.pct(g[1])} to {N.pct(g[2])}) of the flagged rows' (positive: better)")
    ROWS.append({"idea": "I85", "form": label, "season": 0, "gain_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2], "coverage_flagged": ma[0]})


class Rep:
    def __init__(self):
        self.lines = []

    def __call__(self, s=""):
        print(s, flush=True)
        self.lines.append(s)


def main() -> None:
    R = Rep()
    gw = N.gateway()
    ev = N.events(gw.source)
    off = N.history("team-efficiency", "off_next3_ridge", gw).join(ev, on=["game_id", "team"], how="left", suffix="_e")
    de = N.history("team-efficiency", "def_next3_ridge", gw).join(ev, on=["game_id", "team"], how="left", suffix="_e")

    # ---------------------------------------------------------------- I41
    R("== I41: a new head coach's defense, games 1-4 of his first season (team-efficiency's defense, EPA a play allowed, next 3)")
    d = N.walk_shift(de, "coach_new_1_4")
    score(d, "coach_new_1_4", R, "walk-forward shift", "I41")
    # last season's level: the team's mean outcome last season less the league's
    lev = de.group_by("team", "season").agg(m=c("y").mean()).with_columns(lev=c("m") - c("m").mean().over("season"))
    x = de.join(lev.select("team", season=c("season") + 1, prev_lev="lev"), on=["team", "season"], how="left").drop_nulls("prev_lev")
    X = np.column_stack([x["coach_new_1_4"].cast(pl.Float64).to_numpy(), x["prev_lev"].to_numpy(), np.ones(x.height)])
    yy = x["miss"].to_numpy()
    key = N.wkey(x)
    u, inv = np.unique(key, return_inverse=True)
    rng = np.random.default_rng(N.SEED)
    b0 = np.linalg.lstsq(X, yy, rcond=None)[0]
    bs = []
    for _ in range(N.DRAWS):
        pick = rng.integers(0, len(u), len(u))
        idx = np.concatenate([np.flatnonzero(inv == k) for k in pick])
        bs.append(np.linalg.lstsq(X[idx], yy[idx], rcond=None)[0])
    bs = np.array(bs)
    flag_only = yy[X[:, 0] == 1].mean() - yy[X[:, 0] == 0].mean()
    R(f"  the miss on the flag alone {flag_only:+.4f}; beside last season's defense level: flag {b0[0]:+.4f} (90% {np.quantile(bs[:, 0], 0.05):+.4f} to {np.quantile(bs[:, 0], 0.95):+.4f}), level {b0[1]:+.4f} ({np.quantile(bs[:, 1], 0.05):+.4f} to {np.quantile(bs[:, 1], 0.95):+.4f}); 2017-2024 rows with a last season {x.height:,}")
    nc = x.filter(c("coach_new_1_4"))
    R(f"  new coaches' last-season defense level: mean {nc['prev_lev'].mean():+.4f} (league 0), share in the worst third {float((nc['prev_lev'] > x['prev_lev'].quantile(2 / 3)).mean()):.0%}")

    # ---------------------------------------------------------------- I54
    R("\n== I54: the offense after an in-season change of starting QB, games 1-4 (team-efficiency's offense, next 3)")
    d = N.walk_shift(off, "qb_change_1_4")
    score(d, "qb_change_1_4", R, "(a) walk-forward flat shift", "I54")
    t = pl.read_parquet(Path(N.get_config().zone("outputs")) / "qb-talent" / "talent" / QBT / "history.parquet")
    t = t.filter(c("quantity") == "next_game_epa_per_dropback", c("game_id") < "2025").select("game_id", "gsis_id", "as_of", f="mean")
    # the new starter's forecast for this game; the old starter's last forecast before it
    o = off.join(t.select("game_id", c("gsis_id").alias("qb_id"), f_new="f"), on=["game_id", "qb_id"], how="left")
    last = t.sort("as_of").select(c("gsis_id").alias("old_qb"), c("as_of").alias("t_old"), f_old="f")
    kick = t.group_by("game_id").agg(kickoff=c("as_of").min())
    o = o.join(kick, on="game_id", how="left").drop_nulls("kickoff").sort("kickoff")
    o = o.join_asof(last.sort("t_old"), left_on="kickoff", right_on="t_old", by="old_qb", strategy="backward", allow_exact_matches=False)
    o = o.with_columns(diff=pl.when(c("qb_change_1_4")).then(c("f_new") - c("f_old")).otherwise(0.0).fill_null(0.0))
    cover = o.filter(c("qb_change_1_4")).select((c("f_new").is_not_null() & c("f_old").is_not_null()).mean()).item()
    out = []
    for T in range(2017, 2025):
        e = o.filter(c("qb_change_1_4") & (c("season") < T) & (c("diff") != 0))
        b = float((e["diff"] * e["miss"]).sum() / (e["diff"] ** 2).sum()) if e.height >= 10 else 0.0
        out.append(o.filter(c("season") == T).with_columns(adj=c("mean") + b * c("diff"), slope=pl.lit(b)))
    d2 = pl.concat(out)
    R(f"  (b) rows with both QBs' forecasts: {100 * cover:.0f}%; slopes {d2['slope'].min():+.3f} to {d2['slope'].max():+.3f} (EPA a play per EPA a dropback)")
    score(d2, "qb_change_1_4", R, "(b) qb-talent's new-minus-old starter", "I54")
    # (a)+(b): the flat shift fit on (b)'s leftover misses (from 2018: 2017 has no earlier (b) rows)
    d3 = N.walk_shift(d2.with_columns(base=c("mean"), mean=c("adj"), miss=c("y") - c("adj")).drop("adj"), "qb_change_1_4", first=2018)
    d3 = d3.with_columns(mean=c("base"), miss=c("y") - c("base"))
    score(d3, "qb_change_1_4", R, "(a)+(b) against the shipped forecast, 2018-2024", "I54")

    # ---------------------------------------------------------------- I56
    R("\n== I56: the first game after a bye (pace's `_full` forecasts)")
    for v in ("runs_full", "dropbacks_full"):
        h = N.history("pace", v, gw).join(ev.select("game_id", "team", "off_bye"), on=["game_id", "team"], how="left").with_columns(c("off_bye").fill_null(False))
        d = N.walk_shift(h, "off_bye")
        score(d, "off_bye", R, f"{v}: walk-forward shift ({d.filter(c('off_bye'))['shift'].mean():+.2f} a game on average)", "I56")

    # ---------------------------------------------------------------- I85
    R("\n== I85: ranges on games 1-4 after an in-season QB change")
    el = N.history("elo", "margin", gw)
    gflag = ev.group_by("game_id").agg(qb_change_1_4=c("qb_change_1_4").any())
    el = el.join(gflag, on="game_id", how="left").with_columns(c("qb_change_1_4").fill_null(False))
    ranges(el, "qb_change_1_4", R, "Elo's margin (either team flagged)")
    ranges(off, "qb_change_1_4", R, "team-efficiency's offense (next 3)")

    # ---------------------------------------------------------------- I148
    R("\n== I148: after a fast-trait alarm outside known changes, the forecast moved toward the team's last 2 games")
    al = alarms(gw, ev)
    st = gw.source.part("team_game", "stats").select("game_id", "team", "passing_epa", "rushing_epa", "attempts", "sacks_suffered", "carries")
    st = st.with_columns(epa_pp=(c("passing_epa").fill_null(0) + c("rushing_epa").fill_null(0)) / (c("attempts") + c("sacks_suffered").fill_null(0) + c("carries")))
    opp = ev.select("game_id", "team", "opponent")
    stx = st.join(opp, on=["game_id", "team"]).select("game_id", c("opponent").alias("team"), def_pp="epa_pp")
    st = st.select("game_id", "team", "epa_pp").join(stx, on=["game_id", "team"], how="left")
    order = ev.select("game_id", "team", "season", "week").join(st, on=["game_id", "team"], how="left").sort("team", "season", "week")
    order = order.with_columns(
        last2_off=((c("epa_pp").shift(1) + c("epa_pp").shift(2)) / 2).over("team", "season"),
        last2_def=((c("def_pp").shift(1) + c("def_pp").shift(2)) / 2).over("team", "season"),
    ).select("game_id", "team", "last2_off", "last2_def")
    for side, h, col in (("offense", off, "last2_off"), ("defense", de, "last2_def")):
        x = h.join(al, on=["game_id", "team"], how="left").join(order, on=["game_id", "team"], how="left")
        x = x.with_columns(c("alarm").fill_null(False), c("known").fill_null(False)).with_columns(flag=c("alarm") & ~c("known")).drop_nulls(col)
        out = []
        for T in range(2017, 2025):
            e = x.filter(c("flag") & (c("season") < T))
            z = (e[col] - e["mean"]).to_numpy()
            w = float(np.clip((z * e["miss"].to_numpy()).sum() / (z**2).sum(), 0, 1)) if e.height >= 10 else 0.0
            out.append(x.filter(c("season") == T).with_columns(adj=pl.when(c("flag")).then(c("mean") + w * (c(col) - c("mean"))).otherwise(c("mean")), wt=pl.lit(w)))
        dd = pl.concat(out)
        R(f"  {side}: weights {dd['wt'].min():.3f}-{dd['wt'].max():.3f}")
        score(dd, "flag", R, f"{side}: shorter memory after an alarm ({dd['flag'].sum():,} alarm rows 2017-2024)", "I148")
    pl.DataFrame(ROWS).write_csv(N.OUT / "n4_team_seasons.csv")


def alarms(gw, ev) -> pl.DataFrame:
    """Retro 4's alarm (`retro/explore/retro4_i148_change_alarm.py`), on the pinned fast-trait runs:
    the next game after a team-game whose fast traits' standardized misses, averaged over two
    games, sit in the top 5%; `known` = inside a known change's first 4 games."""
    sys.path.insert(0, str(Path(__file__).parents[1] / "explore"))
    from i47_change_lens import history as h47

    fast = [("schemes-v2", "shotgun_shrunk"), ("schemes-v2", "tempo_shrunk"), ("pace", "proe_shrunk"), ("pace", "no_huddle_shrunk")]
    z = gw.source.part("team_game", "schedule").select("game_id", "team", "season", "week")
    for proj, var in fast:
        h = h47(proj, var, gw).filter(c("game_id") < "2025")
        sd = float(h["miss"].std())
        z = z.join(h.select("game_id", "team", (c("miss") / sd).alias(var)), on=["game_id", "team"], how="left")
    names = [v for _, v in fast]
    z = z.filter(pl.all_horizontal(c(n).is_not_null() for n in names)).sort("team", "season", "week")
    z = z.with_columns([((c(n) + c(n).shift(1).over("team", "season")) / np.sqrt(2)).alias(f"two_{n}") for n in names])
    z = z.with_columns(D=pl.mean_horizontal([c(f"two_{n}").abs() for n in names])).drop_nulls("D")
    cut = float(z["D"].quantile(0.95))
    z = z.with_columns(alarm=c("D") >= cut, next_game=c("game_id").shift(-1).over("team", "season"))
    known = ev.select("game_id", "team", known=c("coach_new_1_4") | c("qb_change_1_4") | (c("since_qb").is_between(1, 4).fill_null(False)))
    al = z.drop_nulls("next_game").select(c("next_game").alias("game_id"), "team", "alarm")
    return al.join(known, on=["game_id", "team"], how="left")


if __name__ == "__main__":
    main()
