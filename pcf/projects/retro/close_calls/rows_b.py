# ruff: noqa: E501
"""Nine more rows: I432, I1242, I745, I1127, I1720, I942, H202, I604, I686. Run with run2.py.

CC_NEW=old reproduces the first result; 2024 is the dry run; 2025 the one read. Original code is reused
where it runs on a swapped loader; otherwise the smallest rebuild, and the note says so.
"""

from __future__ import annotations

import itertools
import sys
import types
from functools import cache

import numpy as np
import polars as pl

import measure as M
import reader as R
from rows_a import PROJECTS, patch

c = pl.col
OLD = R.MODE == "old"
NEW = R.NEW
LAST = 2024 if OLD else NEW  # the last season a frame holds
nan = float("nan")


def slope1(y, x) -> float:
    xc = x - x.mean()
    return float((xc * (y - y.mean())).sum() / (xc * xc).sum())


def games(first: int) -> pl.DataFrame:
    """Finished regular-season games with margin, line and a season-week key."""
    s = M.sched().filter(c("season").is_between(first, LAST))
    return s.with_columns(margin=(c("home_score") - c("away_score")).cast(pl.Float64), sw=c("season").cast(pl.Int64) * 100 + c("week").cast(pl.Int64))


# ---------------------------------------------------------------- I432: the EPA margin as a second reading
def i432():
    """% less squared error from reading the EPA margin too (settings tuned on 2010-2015, the first code's filter)."""
    pb = M.pbp(2006).filter(c("play_type").is_in(["run", "pass"]) & c("epa").is_not_null())
    st = pb.with_columns(home=c("posteam") == c("home_team")).group_by("game_id", "home").agg(s=c("epa").sum(), n=pl.len(), v=c("epa").var())
    h = st.filter(c("home")).select("game_id", hs=c("s"), hv=c("n") * c("v"))
    a = st.filter(~c("home")).select("game_id", as_=c("s"), av=c("n") * c("v"))
    g = games(2006).join(h, on="game_id").join(a, on="game_id").with_columns(epa_m=c("hs") - c("as_"), evar=c("hv") + c("av")).sort("season", "week", "game_id")
    src = (PROJECTS / "team-strength/explore/second_look.py").read_text(encoding="utf-8")
    body = src[src.index("teams = sorted(") : src.index('\ny = G["margin"]')]
    fit = g if OLD else g.filter(c("season") < NEW)
    ns = {"np": np, "pl": pl, "g": g, "c": c, "k": np.polyfit(fit["epa_m"].to_numpy(), fit["margin"].to_numpy(), 1)}
    exec(compile(body, "second_look.run", "exec"), ns)
    run, G = ns["run"], ns["G"]
    y, season = G["margin"].astype(float), G["season"]
    tune = (season >= 2010) & (season <= 2015)

    def mse(p):
        return float(np.mean((y[tune] - p[tune]) ** 2))

    best = min(itertools.product([170, 200, 250, 300], [0.5, 1.0, 1.5, 2.25], [0.35, 0.5, 0.65], [4, 9, 16]), key=lambda s: mse(run(*s)))
    plain = run(*best)
    with_epa = min((run(*best, "i432", Re=re) for re in [400, 800, 1600, 3200, 6400]), key=mse)
    test = (season >= 2016) if OLD else (season == NEW)
    e0, e1 = (y[test] - plain[test]) ** 2, (y[test] - with_epa[test]) ** 2
    return 100 * (1 - e1.sum() / e0.sum()), int(test.sum()), "% less squared error on the margin"


# ---------------------------------------------------------------- I1242: the quarterback's runs
def i1242():
    m = patch("player-or-team/qb_runs.py", [
        ('p = pl.concat([pl.read_parquet(glob.glob(f"{PBP}{s}/*.parquet")[0], columns=col).with_columns(c("season").cast(pl.Int32), *[c(k).cast(pl.Float64) for k in ("epa", "pass", "rush", "qb_dropback", "qb_scramble", "qb_kneel", "qb_spike", "two_point_attempt")]) for s in range(2006, 2025)])',
         'p = R.raw("pbp", col, first=2006).with_columns(c("season").cast(pl.Int32), *[c(k).cast(pl.Float64) for k in ("epa", "pass", "rush", "qb_dropback", "qb_scramble", "qb_kneel", "qb_spike", "two_point_attempt")])'),
        ("for k in range(first, 2025):", f"for k in range(first, {LAST + 1}):"),
    ], stop="def skill")  # fmt: skip
    t = m.table()
    d = t.join(t.select("q", season=c("season") - 1, y="new", yoff="off", n2="n", team2="team"), on=["q", "season"]).sort("season", "q")
    who = None if OLD else (d["season"].to_numpy() + 1 == NEW)
    r = m.gain(d, "old", "new", "y", who)
    return r[0], r[3], "% less squared error forecasting his next season"


# ---------------------------------------------------------------- I745: a readable play-caller
def i745():
    src = (PROJECTS / "coaching-choices/explore/first_look.py").read_text(encoding="utf-8")

    def grab(name: str) -> str:
        i = src.index(f"def {name}(")
        j = src.index("\n\n\n", i)
        return src[i:j]

    feat = ["qtr", "game_seconds_remaining", "half_seconds_remaining", "score_differential", "down", "ydstogo", "yardline_100",
            "posteam_timeouts_remaining", "defteam_timeouts_remaining", "wp"]  # fmt: skip
    cols = sorted(set(feat) | {"season", "week", "game_id", "play_id", "posteam", "home_team", "home_coach", "away_coach",
                               "play_type", "pass", "rush", "qb_kneel", "qb_spike", "two_point_attempt", "epa", "season_type"})  # fmt: skip
    p = R.raw("pbp", cols, first=1999).filter(c("season_type") == "REG")
    p = p.with_columns(c("down").fill_null(0)).with_columns(c(feat).cast(pl.Float64), c("play_id").cast(pl.Int64), c("season").cast(pl.Int32))
    p = p.filter(c("wp").is_not_null() & c("wp").is_not_nan() & (c("two_point_attempt").fill_null(0) == 0))
    p = p.with_columns(coach=pl.when(c("posteam") == c("home_team")).then(c("home_coach")).otherwise(c("away_coach")))
    pr = p.filter(c("down").is_between(1, 3) & c("play_type").is_in(["pass", "run"]) & ((c("pass") == 1) | (c("rush") == 1))
                  & (c("qb_kneel").fill_null(0) == 0) & (c("qb_spike").fill_null(0) == 0)).with_columns(y=(c("pass") == 1).cast(pl.Float64))  # fmt: skip
    # no re-sort: the model's early-stopping split depends on the row order the first run had
    from sklearn.ensemble import HistGradientBoostingClassifier as HGC

    ns = {"np": np, "pl": pl, "c": c, "HGC": HGC, "P": {"max_iter": 200, "learning_rate": 0.1, "max_leaf_nodes": 31, "min_samples_leaf": 100, "random_state": 0}}
    for name in ("walk", "ll", "surprise", "coach_table"):
        exec(grab(name), ns)
    seasons = range(2002, 2025) if OLD else (NEW - 1, NEW)
    pr = pr.join(ns["walk"](pr, feat, seasons), on=["game_id", "play_id"])
    hc = pr.with_columns(unit=c("coach"))
    t, _, _ = ns["coach_table"](hc, 400)
    t = t.join(hc.group_by("unit", "season").agg(e=c("epa").mean()).with_columns(c("season").cast(pl.Int64)), on=["unit", "season"])
    a = t.join(t.with_columns(season=c("season") - 1), on=["unit", "season"], suffix="_n").sort("unit", "season")
    if not OLD:
        a = a.filter(c("season") == NEW - 1)
    zs = ((a["s"] - a["s"].mean()) / a["s"].std()).to_numpy()
    X = np.column_stack([np.ones(a.height), a["e"].to_numpy(), zs])
    return float(np.linalg.lstsq(X, a["e_n"].to_numpy(), rcond=None)[0][2]), a.height, "next season's EPA a snap per sd of surprise"


# ---------------------------------------------------------------- I1127: late pressure after long drives
def i1127():
    seasons = "range(2016, 2025)" if OLD else f"range({NEW}, {NEW + 1})"
    m = patch("game-simulator/explore/looks.py", [
        ('''    assert max(seasons) <= 2024
    return pl.concat(
        [pl.read_parquet(f"{ROOT}/play/{source}/season={s}/*.parquet").select(columns) for s in seasons],
        how="vertical_relaxed",
    )''', '''    return R.table(f"play/{source}", columns, first=min(seasons)).filter(c("game_id").str.slice(0, 4).cast(pl.Int32).is_in(list(seasons))).select(columns)'''),
        ('ros = pl.concat([pl.read_parquet(f"{ROOT}/player_game/roster/season={s}/*.parquet") for s in seasons], how="diagonal_relaxed")',
         'ros = R.table("player_game/roster", ["gsis_id", "position", "season", "game_id"], first=min(seasons)).filter(c("season").cast(pl.Int32).is_in(list(seasons))).with_columns(c("season").cast(pl.Int32))'),
        ("def i1127() -> None:\n    seasons = range(2016, 2025)", f"def i1127():\n    seasons = {seasons}"),
        ('    a, b = slope(d, "pressure", ["run_so_far", "front10"], cells)\n', '    a, b = slope(d, "pressure", ["run_so_far", "front10"], cells)\n    return a[0], d.drop_nulls("pressure").height\n'),
    ], stop="# --- I1128")  # fmt: skip
    m.BOOT = 2
    v, n = m.i1127()
    return v, n, "pressure rate (share) per 10 more offense plays"


# ---------------------------------------------------------------- I1720: the big runs' part
def i1720():
    import pandas as pd

    years = tuple(range(2016, 2025)) if OLD else (NEW,)
    fake = types.ModuleType("common")
    fake.Z90 = 1.645

    def pbp(seasons, columns):
        cols = sorted({*columns, "game_id", "play_id", "season", "season_type"})
        d = R.raw("pbp", cols, first=min(seasons)).filter((c("season_type") == "REG") & c("season").is_in(list(seasons)))
        return d.with_columns(c("play_id").cast(pl.Int64)).to_pandas()

    def participation(seasons, columns):
        d = R.raw("participation", ["game_id", "play_id", *columns], first=min(seasons), rename={"nflverse_game_id": "game_id"})
        d = d.filter(c("game_id").str.slice(0, 4).cast(pl.Int32).is_in(list(seasons)))
        return d.with_columns(c("play_id").cast(pl.Int64)).select("game_id", "play_id", *columns).to_pandas()

    def charting(seasons):
        # play action isn't used by this row; the column is only there for games.py's merge
        return pd.DataFrame({"game_id": pd.Series([], dtype=object), "play_id": pd.Series([], dtype="int64"), "is_play_action": pd.Series([], dtype=object)})

    fake.pbp, fake.participation, fake.charting = pbp, participation, charting
    saved = sys.modules.get("common")
    sys.modules["common"] = fake
    try:
        m = patch("natural-experiments/chains/games.py", [("YEARS = tuple(range(2016, 2025))", f"YEARS = {years}")])
    finally:
        if saved is None:
            del sys.modules["common"]
        else:
            sys.modules["common"] = saved
    t = m.team_games(m.plays())
    fe = [t.off.to_numpy(), t.def_.to_numpy()]
    sb = m.unit(t.big_part1.to_numpy(), fe)
    x1 = np.column_stack([t.big_part1 / sb, t.rest1, t.fd1, t.home])
    b = m.slopes(t.fd2.to_numpy(), x1, fe, np.ones(len(t)))
    return float(b[0]), len(t), "second-half first downs a dropback per sd of first-half big-run part"


# ---------------------------------------------------------------- I942: a starting defensive back out
def i942():
    first = 2015  # a 2016 starter is picked on 2015 snaps
    snaps = R.table("player_game/snaps", ["gsis_id", "game_id", "season", "defense_snaps"], first=first)
    ro = R.table("player_game/roster", ["gsis_id", "game_id", "season", "week", "team", "position", "on_roster", "depth_chart_position"], first=first)
    ro = ro.with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32), c("team").replace(M.TEAM_FIX))
    snaps = snaps.with_columns(c("season").cast(pl.Int32))
    gm = M.sched().select("game_id", "season", "week")
    db = ["DB", "CB", "S", "FS", "SS", "SAF"]
    g = ro.select("gsis_id", "game_id", "season", "week", "team", "position").join(snaps.select("gsis_id", "game_id", "defense_snaps"), on=["gsis_id", "game_id"], how="left")
    g = g.filter(c("position").is_in(db) & c("game_id").is_in(gm["game_id"].implode()) & (c("defense_snaps") > 0)).with_columns(snaps=c("defense_snaps"))
    mx = g.group_by("game_id", "team").agg(mx=c("snaps").max())
    ps = g.join(mx, on=["game_id", "team"]).with_columns(on=c("snaps") / c("mx").clip(lower_bound=1) >= 0.5)
    ps = ps.group_by("gsis_id", "season").agg(tot=c("snaps").sum(), n_on=c("on").sum()).filter(c("n_on") >= 8).with_columns(season=c("season") + 1)
    cand = g.select("gsis_id", "team", "season").unique().join(ps.select("gsis_id", "season", "tot"), on=["gsis_id", "season"])
    st = cand.filter(c("tot").rank("ordinal", descending=True).over("team", "season") <= 3).select("gsis_id", "team", "season")
    st = st.filter(c("season") >= 2016)
    rw = R.table("roster_week/status", ["gsis_id", "team", "season", "week", "status"], first=2016).with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32), c("team").replace(M.TEAM_FIX))
    tw = pl.concat([gm.join(M.sched().select("game_id", team=f"{h}_team"), on="game_id") for h in ("home", "away")]).with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))
    week = rw.join(tw, on=["team", "season", "week"]).select("gsis_id", "team", "season", "game_id").unique()  # on that week's roster table
    x = st.join(week, on=["gsis_id", "team", "season"]).join(g.select("gsis_id", "game_id", "snaps"), on=["gsis_id", "game_id"], how="left")
    x = x.with_columns(absent=c("snaps").fill_null(0) < 5)
    tg = x.group_by("game_id", "team").agg(n_abs=c("absent").sum().cast(pl.Float64))
    pb = M.pbp(2016).filter((c("qb_dropback") == 1) & c("epa").is_not_null() & c("defteam").is_not_null())
    y = pb.group_by("game_id", "season", team="defteam").agg(n=pl.len(), y=c("epa").mean())
    f = y.join(tg, on=["game_id", "team"])
    if not OLD:
        f = f.filter(c("season") == NEW)
    f = f.with_columns(cl=c("team") + c("season").cast(pl.String))
    f = f.with_columns(xd=c("n_abs") - (c("n_abs") * c("n")).sum().over("cl") / c("n").sum().over("cl"),
                       yd=c("y") - (c("y") * c("n")).sum().over("cl") / c("n").sum().over("cl"))  # fmt: skip
    w, xd, yd = f["n"].to_numpy(), f["xd"].to_numpy(), f["yd"].to_numpy()
    return float((w * xd * yd).sum() / (w * xd * xd).sum()), f.height, "EPA a dropback per absent starting DB, within team-season"


# ---------------------------------------------------------------- VOE on a game (H202, I604)
VOE_RUN = "outputs/voe/1ac8bb36ae324e7fb24a2ab84b54a9e6/history.parquet"
JOBS = ["qb", "back", "receiver", "line", "rush", "cover", "run_d"]
OFF_JOBS = ["qb", "back", "receiver", "line"]
SHIP = ["qb", "back", "receiver", "rush", "run_d"]


@cache
def voe_values() -> pl.DataFrame:
    """Last season's value a chance, keyed to the season it is used in: nothing from the new season."""
    # season values, so not through read(): only seasons before the new one are kept
    h = R.facts(VOE_RUN, ["gsis_id", "job", "value", "season"], year="season").filter(c("season").cast(pl.Int32) < NEW)
    return h.filter(c("job").is_in(JOBS)).select("gsis_id", "job", "value", use_in=c("season").cast(pl.Int32) + 1).unique(["gsis_id", "use_in", "job"])


@cache
def weights() -> pl.DataFrame:
    """The first code's weights(), in memory: roster, usual snap share before kickoff, Out or Doubtful."""
    sch = R.table("game/schedule", ["game_id", "season", "kickoff"], first=2015).select("game_id", "kickoff")
    sn = R.table("player_game/snaps", ["gsis_id", "game_id", "season", "offense_pct", "defense_pct"], first=2015)
    sn = sn.with_columns(c("offense_pct", "defense_pct").fill_null(0.0)).join(sch, on="game_id").sort("gsis_id", "kickoff")
    sn = sn.with_columns(w_off=c("offense_pct").rolling_mean(3, min_samples=1).over("gsis_id"), w_def=c("defense_pct").rolling_mean(3, min_samples=1).over("gsis_id"))
    sn = sn.with_columns(kickoff=c("kickoff") + pl.duration(microseconds=1)).select("gsis_id", "kickoff", "w_off", "w_def").sort("kickoff")
    ro = R.table("player_game/roster", ["gsis_id", "game_id", "season", "team", "position", "on_roster"], first=2016).filter(c("on_roster"))
    ro = ro.with_columns(c("season").cast(pl.Int32), c("team").replace(M.TEAM_FIX)).unique(["gsis_id", "game_id"], keep="first", maintain_order=True)
    ro = ro.join(sch, on="game_id").sort("kickoff")
    ro = ro.join_asof(sn, on="kickoff", by="gsis_id", strategy="backward").with_columns(c("w_off", "w_def").fill_null(0.0))
    inj = R.table("player_game/injury", ["gsis_id", "game_id", "season", "report_status"], first=2016).filter(c("report_status").is_in(["Out", "Doubtful"]))
    inj = inj.select("gsis_id", "game_id").unique().with_columns(out=pl.lit(True))
    return ro.join(inj, on=["gsis_id", "game_id"], how="left").with_columns(c("out").fill_null(False)).drop("kickoff")


def h202():
    v = voe_values()
    x = weights().join(v, left_on=["gsis_id", "season"], right_on=["gsis_id", "use_in"], how="inner")
    x = x.with_columns(contrib=c("value") * pl.when(c("job").is_in(OFF_JOBS)).then(c("w_off")).otherwise(c("w_def")))
    per = x.group_by("game_id", "team").agg(miss=c("contrib").filter(c("out") & c("job").is_in(SHIP)).sum())
    g = games(2016).filter((c("location") != "Neutral") & c("spread_line").is_not_null())
    for side in ("home", "away"):
        g = g.join(per.select("game_id", c("team").alias(f"{side}_team"), c("miss").alias(f"{side[0]}_miss")), on=["game_id", f"{side}_team"], how="left")
    g = g.with_columns(x=c("a_miss").fill_null(0.0) - c("h_miss").fill_null(0.0), res=c("margin") - c("spread_line"))
    sd = float(g.filter(c("season") <= 2018)["x"].std())
    if not OLD:
        g = g.filter(c("season") == NEW)
    return slope1(g["res"].to_numpy(), g["x"].to_numpy() / sd), g.height, "points beyond the spread per sd of the lineup edge"


# ---------------------------------------------------------------- I604: depth when a starter is out
GROUPS = {"qb": (["QB"], 1, ["qb"]), "back": (["RB"], 1, ["back"]), "receiver": (["WR", "TE"], 4, ["receiver"]), "front": (["DL", "LB"], 7, ["rush", "run_d"])}


def elo_history() -> pl.DataFrame:
    h = R.read("outputs/elo/margin/21082e26cec94ea1920081554197d201/history.parquet", ["game_id", "quantity", "mean"])
    return h.filter(c("quantity") == "home_margin").select("game_id", elo=c("mean")).unique("game_id")


def elo_rebuilt() -> pl.DataFrame:
    """The simple Elo margin (rating gap and home field), walked with PCF's own ratings code and fit on
    seasons before the new one. The saved Elo history ends in 2024."""
    from pcf.experts.elo.ratings import DEFAULT, Walk, season_priors

    s = games(1999).sort("season", "week", "game_id")
    res = s.select("game_id", "season", "week", "home_team", "away_team", neutral=c("location") == "Neutral",
                   home_pts=c("home_score").cast(pl.Float64), away_pts=c("away_score").cast(pl.Float64), margin="margin",
                   total=(c("home_score") + c("away_score")).cast(pl.Float64))  # fmt: skip
    walk, out = Walk(season_priors(res, DEFAULT), DEFAULT), []
    for _, wk in res.group_by(["season", "week"], maintain_order=True):
        rows = wk.to_dicts()
        for r in rows:
            e = walk.edges(r["season"], r["home_team"], r["away_team"], r["neutral"])
            out.append((r["game_id"], r["season"], r["margin"], e["gap"], e["hfa"]))
        for r in rows:
            walk.add(r)
    d = pl.DataFrame(out, schema=["game_id", "season", "margin", "gap", "hfa"], orient="row")
    fit = d.filter(c("season").is_between(2002, NEW - 1))
    b = np.linalg.lstsq(fit.select("gap", "hfa").to_numpy(), fit["margin"].to_numpy(), rcond=None)[0]
    return d.select("game_id", elo=pl.Series(d.select("gap", "hfa").to_numpy() @ b))


def i604():
    v = voe_values()
    x = weights()
    parts = []
    for name, (pos, n, jobs) in GROUPS.items():
        side = "w_def" if name == "front" else "w_off"
        val = v.filter(c("job").is_in(jobs)).group_by("gsis_id", "use_in").agg(value=c("value").sum())
        p = x.filter(c("position").is_in(pos)).join(val, left_on=["gsis_id", "season"], right_on=["gsis_id", "use_in"], how="left").with_columns(c("value").fill_null(0.0))
        p = p.sort(["game_id", "team", side, "gsis_id"], descending=[False, False, True, False]).with_columns(rank=pl.int_range(pl.len()).over("game_id", "team"))
        out_ = p.group_by("game_id", "team").agg(out=(c("out") & (c("rank") < n) & (c(side) > 0)).any())
        behind = p.filter((c("rank") >= n) & ~c("out")).group_by("game_id", "team", maintain_order=True).head(2).group_by("game_id", "team").agg(depth=c("value").mean())
        parts.append(out_.join(behind, on=["game_id", "team"], how="left").with_columns(group=pl.lit(name)))
    d = pl.concat(parts).with_columns(c("depth").fill_null(0.0))
    g = games(2017).join(elo_history() if OLD else elo_rebuilt(), on="game_id")
    t = pl.concat([g.select("game_id", "season", team=c(f"{h}_team"), res=sign * (c("margin") - c("elo"))) for h, sign in (("home", 1.0), ("away", -1.0))])
    d = d.join(t, on=["game_id", "team"])
    zs = []
    for s in (range(2019, 2025) if OLD else (NEW,)):
        for name in GROUPS:
            past = d.filter((c("group") == name) & (c("season") < s))["depth"]
            part = d.filter((c("group") == name) & (c("season") == s))
            zs.append(part.with_columns(z=(c("depth") - past.mean()) / past.std()))
    o = pl.concat(zs).filter(c("out")).with_columns(yc=c("res") - c("res").mean().over("group"), xc=c("z") - c("z").mean().over("group"))
    value = float((o["xc"] * o["yc"]).sum() / (o["xc"] ** 2).sum())
    return value, o.height, "points against Elo per sd of depth" + ("" if OLD else " (Elo rebuilt, simple form)")


# ---------------------------------------------------------------- I686: the early-season hangover
def i686():
    h = R.read("outputs/team-efficiency/off_next3_change/0d6fc9fb783b4198aafb17dc3f730bf1/history.parquet", ["game_id", "team", "off_rating", "def_rating"])
    r = h.unique(["game_id", "team"]).with_columns(season=c("game_id").str.slice(0, 4).cast(pl.Int32), week=c("game_id").str.slice(5, 2).cast(pl.Int32), team=c("team").replace(M.TEAM_FIX))
    g = games(1999).filter((c("location") != "Neutral") & c("spread_line").is_not_null()).with_columns(res=c("margin") - c("spread_line"))
    hr = g.join(r.select("game_id", home_team="team", ho="off_rating", hd="def_rating"), on=["game_id", "home_team"]).join(
        r.select("game_id", away_team="team", ao="off_rating", ad="def_rating"), on=["game_id", "away_team"])  # fmt: skip
    f16 = hr.filter(c("season") == 2016)
    co = np.linalg.lstsq(np.column_stack([np.ones(f16.height), (f16["ho"] - f16["ao"]).to_numpy(), (f16["hd"] - f16["ad"]).to_numpy()]), f16["margin"].to_numpy(), rcond=None)[0]
    r = r.with_columns(net=co[1] * c("off_rating") + co[2] * c("def_rating"))
    wk1 = r.sort("week").group_by("team", "season").agg(net1=c("net").first())
    all_ = games(1999)
    tg = pl.concat([all_.select("season", team=c(f"{h_}_team"), m=sign * c("margin")) for h_, sign in (("home", 1.0), ("away", -1.0))])
    rec = tg.group_by("team", season=c("season") + 1).agg(ws=pl.when(c("m") > 0).then(1.0).when(c("m") == 0).then(0.5).otherwise(0.0).mean())
    hang = wk1.join(rec, on=["team", "season"], how="inner").filter(c("season") >= 2017)
    fit = hang if OLD else hang.filter(c("season") < NEW)
    co2 = np.polyfit(fit["ws"].to_numpy(), fit["net1"].to_numpy(), 1)
    hang = hang.with_columns(gap=c("net1") - (co2[0] * c("ws") + co2[1]))
    sd = float((hang if OLD else hang.filter(c("season") < NEW))["gap"].std())
    eh = g.filter(c("week") <= 4).join(hang.select(home_team="team", season="season", hg="gap"), on=["home_team", "season"]).join(
        hang.select(away_team="team", season="season", ag="gap"), on=["away_team", "season"])  # fmt: skip
    if not OLD:
        eh = eh.filter(c("season") == NEW)
    x = (eh["hg"] - eh["ag"]).to_numpy() / sd
    return slope1(eh["res"].to_numpy(), x), eh.height, "points beyond the spread per sd, weeks 1-4"


ROWS = {"I432": (i432, 1), "I1242": (i1242, 1), "I745": (i745, 1), "I1127": (i1127, 1), "I1720": (i1720, 1), "I942": (i942, 1), "H202": (h202, 1), "I604": (i604, 1), "I686": (i686, 1)}
# the first results as published (I432: tie, small; I1242 +1.13%)
OLDVAL = {"I432": nan, "I1242": 1.13, "I745": 0.003, "I1127": 0.006, "I1720": 0.0017, "I942": 0.008, "H202": 0.24, "I604": 0.32, "I686": 0.44}
