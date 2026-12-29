# ruff: noqa: E501
"""Each measured row's number on any list of test seasons, read only through reader.py.

Run from pcf/:  python projects/retro/close_calls/measure.py old     # reproduce the first numbers (needs CC_NEW=old)
                CC_NEW=2024 python ... measure.py new               # dry run
                CC_NEW=2025 python ... measure.py new               # the one read of 2025
Each function returns (value, cases). Designs follow the original scripts named in LIST.md.
"""

from __future__ import annotations

import sys
from functools import cache

import numpy as np
import polars as pl
import reader as R
from sklearn.ensemble import HistGradientBoostingRegressor

from pcf.data.clean.standard import standard_teams

c = pl.col
NEW = R.NEW
TEAM_FIX = {"OAK": "LV", "SD": "LAC", "STL": "LA", "JAC": "JAX"}
PBP = ["game_id", "play_id", "season", "week", "season_type", "home_team", "away_team", "posteam", "defteam", "play_type", "epa", "qb_dropback",
       "qb_spike", "qb_scramble", "sack", "down", "ydstogo", "yardline_100", "qtr", "game_half", "wp", "game_seconds_remaining", "half_seconds_remaining",
       "score_differential", "posteam_score", "defteam_score", "passer_player_id", "air_yards", "two_point_attempt", "penalty", "penalty_team",
       "penalty_type", "run_gap", "run_location", "yards_gained", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id", "rush_attempt"]  # fmt: skip


@cache
def pbp(first: int = 2006) -> pl.DataFrame:
    """Regular-season plays from `first` to the new season (week 16 at most), team codes joined across moves."""
    p = R.raw("pbp", PBP, first=first).filter(c("season_type") == "REG")
    p = p.with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32), *[c(k).replace(TEAM_FIX) for k in ("posteam", "defteam", "home_team", "away_team", "penalty_team")])
    return p.sort("game_id", "play_id")


@cache
def part() -> pl.DataFrame:
    d = R.raw("participation", ["game_id", "play_id", "time_to_throw", "was_pressure", "defenders_in_box"], first=2016, rename={"nflverse_game_id": "game_id"})
    return d.with_columns(c("play_id").cast(pl.Int64), c("defenders_in_box").cast(pl.Float64, strict=False)).unique(["game_id", "play_id"])


@cache
def sched() -> pl.DataFrame:
    s = R.schedule(["game_id", "season", "week", "game_type", "location", "home_team", "away_team", "home_score", "away_score", "spread_line", "total_line",
                    "home_moneyline", "away_moneyline", "home_qb_id", "away_qb_id", "home_coach", "away_coach"])  # fmt: skip
    s = s.filter((c("game_type") == "REG") & c("home_score").is_not_null()).with_columns(c("home_team").replace(TEAM_FIX), c("away_team").replace(TEAM_FIX), c("season").cast(pl.Int32))
    return s.sort("season", "week", "game_id")


def team_rows() -> pl.DataFrame:
    s = sched()
    return pl.concat([s.select("game_id", "season", "week", team=c(f"{h}_team"), qb=c(f"{h}_qb_id"), coach=c(f"{h}_coach")) for h in ("home", "away")]).sort("team", "season", "week")


def ols(y: np.ndarray, *x: np.ndarray) -> np.ndarray:
    X = np.column_stack([np.ones(len(y)), *x])
    return np.linalg.lstsq(X, y, rcond=None)[0]


def corr(a, b) -> float:
    return float(np.corrcoef(np.asarray(a, float), np.asarray(b, float))[0, 1])


# ---------------------------------------------------------------- market rows
def i87(seasons):
    """Closing total's miss in games 1-4 after an in-season QB change, less the same weeks' other games."""
    t = team_rows().with_columns(prev=c("qb").shift(1).over("team", "season"))
    t = t.with_columns(ch=(c("qb") != c("prev")).fill_null(False))
    t = t.with_columns(grp=c("ch").cum_sum().over("team", "season"))
    t = t.with_columns(since=pl.when(c("grp") > 0).then(pl.int_range(1, pl.len() + 1).over("team", "season", "grp")))
    flag = t.group_by("game_id").agg(f=c("since").is_between(1, 4).fill_null(False).any())
    g = sched().filter(c("season").is_in(seasons)).drop_nulls("total_line").join(flag, on="game_id")
    g = g.with_columns(miss=c("home_score") + c("away_score") - c("total_line"))
    base = g.filter(~c("f")).group_by("season", "week").agg(b=c("miss").mean())
    f = g.filter(c("f")).join(base, on=["season", "week"])
    return float((f["miss"] - f["b"]).mean()), f.height


def i681(seasons):
    """Wins beyond the spread's win chance per point of moneyline gap; the spread's chance fit on 2007-2012."""
    s = sched().filter(c("location") != "Neutral").drop_nulls(["spread_line", "home_moneyline", "away_moneyline"]).filter(c("season") >= 2007)
    imp = lambda k: pl.when(c(k) < 0).then(-c(k) / (-c(k) + 100)).otherwise(100 / (c(k) + 100))  # noqa: E731
    m = s.with_columns(ph=imp("home_moneyline"), pa=imp("away_moneyline"), margin=c("home_score") - c("away_score"))
    m = m.with_columns(p_ml=c("ph") / (c("ph") + c("pa")), win=pl.when(c("margin") > 0).then(1.0).when(c("margin") == 0).then(0.5).otherwise(0.0))
    fit = m.filter(c("season") <= 2012)
    xs, ys = fit["spread_line"].to_numpy(), fit["win"].to_numpy()
    b = np.array([0.0, 0.15])
    X = np.column_stack([np.ones(len(xs)), xs])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ b))
        b = b + np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]), X.T @ (ys - p))
    t = m.filter(c("season").is_in(seasons))
    p_sp = 1 / (1 + np.exp(-(b[0] + b[1] * t["spread_line"].to_numpy())))
    gap = t["p_ml"].to_numpy() - p_sp
    return float(ols(t["win"].to_numpy() - p_sp, gap)[1]), t.height


# ---------------------------------------------------------------- run rows
def i193(seasons):
    """Lead backs who moved (s-1 to s) and lead again: new team's split on his old split, its old split held."""
    p = pbp().filter((c("rush_attempt") == 1) & (c("two_point_attempt") == 0))
    who = R.raw("pbp", ["game_id", "play_id", "rusher_player_id"], first=2006).with_columns(c("play_id").cast(pl.Int64))
    st = R.table("roster_week", ["gsis_id", "season", "position"], first=2016).drop_nulls().unique(["gsis_id", "season"]).with_columns(c("season").cast(pl.Int32))
    old = R.raw("weekly_rosters", ["gsis_id", "season", "position"], first=2006).drop_nulls().unique(["gsis_id", "season"]).with_columns(c("season").cast(pl.Int32))
    del st
    p = p.join(who, on=["game_id", "play_id"], how="left").join(old, left_on=["rusher_player_id", "season"], right_on=["gsis_id", "season"], how="left")
    ts = p.filter(c("position").is_in(["RB", "FB"])).group_by("posteam", "season", "rusher_player_id").agg(car=pl.len())
    ts = ts.sort(["car", "rusher_player_id"], descending=[True, False])
    lead = ts.group_by("posteam", "season", maintain_order=True).agg(lead=c("rusher_player_id").first(), top=c("car").first(), tot=c("car").sum())
    lead = lead.with_columns(split=c("top") / c("tot"))
    nxt = ts.group_by("rusher_player_id", "season", maintain_order=True).agg(team2=c("posteam").first())
    mv = lead.rename({"lead": "rusher_player_id"}).join(nxt.with_columns(season=c("season") - 1), on=["rusher_player_id", "season"]).filter(c("team2") != c("posteam"))
    mv = mv.join(lead.select(team2="posteam", season=c("season") - 1, b_next="split", b_lead="lead"), on=["team2", "season"])
    mv = mv.join(lead.select(team2="posteam", season="season", b_prev="split"), on=["team2", "season"])
    mv = mv.filter((c("b_lead") == c("rusher_player_id")) & (c("season") + 1).is_in(seasons)).sort("season", "rusher_player_id")
    if mv.height < 4:
        return float("nan"), mv.height
    return float(ols(mv["b_next"].to_numpy(), mv["split"].to_numpy(), mv["b_prev"].to_numpy())[1]), mv.height


# ---------------------------------------------------------------- coach rows
def i1077(seasons):
    """Coaches' opening-two-drives edge: correlation of the edge in the test seasons with the same coach's mean
    edge in his earlier seasons (coaches with 2 or more earlier seasons). With all seasons there is no split-half,
    so `old` reports the original's odd/even r instead (see i1077_halves)."""
    e = edges()
    t = e.filter(c("season").is_in(seasons))
    prior = e.join(t.select("coach", cut=c("season")), on="coach").filter(c("season") < c("cut")).group_by("coach", "cut").agg(m=c("edge").mean(), k=pl.len())
    j = t.join(prior, left_on=["coach", "season"], right_on=["coach", "cut"]).filter(c("k") >= 2).sort("season", "team")
    return corr(j["edge"], j["m"]), j.height


@cache
def edges() -> pl.DataFrame:
    p = R.table("play/pbp", ["game_id", "play_id", "season", "season_type", "play_type", "epa", "down", "ydstogo", "yardline_100", "posteam", "drive", "two_point_attempt"], first=1999)
    p = standard_teams(p.filter(c("season_type") == "REG"), "posteam").with_columns(c("season").cast(pl.Int32))
    p = p.filter(c("play_type").is_in(["run", "pass"]) & c("epa").is_not_null() & (c("two_point_attempt") == 0) & c("down").is_not_null() & c("drive").is_not_null())
    p = p.with_columns(dist=c("ydstogo").clip(1, 15).cast(pl.Int32), field=(c("yardline_100") // 10).cast(pl.Int32), dn=c("down").cast(pl.Int32))
    out = []
    for s in sorted(p["season"].unique()):
        if s == 1999:
            continue
        fit = p.filter(c("season") < s).group_by("dn", "dist", "field").agg(exp=c("epa").mean())
        out.append(p.filter(c("season") == s).join(fit, on=["dn", "dist", "field"], how="left"))
    p = pl.concat(out).with_columns(res=c("epa") - c("exp").fill_null(0.0))
    d = p.select("game_id", "posteam", "drive").unique().sort("game_id", "posteam", "drive").with_columns(no=pl.int_range(pl.len()).over("game_id", "posteam"))
    p = p.join(d, on=["game_id", "posteam", "drive"])
    e = p.group_by("posteam", "season").agg(edge=c("res").filter(c("no") < 2).mean() - c("res").filter(c("no") >= 2).mean())
    k = team_rows().group_by("team", "season", "coach").len().sort(["len", "coach"], descending=[True, False]).group_by("team", "season", maintain_order=True).first()
    return e.rename({"posteam": "team"}).join(k.drop("len"), on=["team", "season"]).sort("team", "season")


def i1077_halves():
    d = edges().filter(c("season") <= 2024).sort("coach", "season").with_columns(no=pl.int_range(pl.len()).over("coach"))
    h = d.group_by("coach").agg(n=pl.len(), odd=c("edge").filter(c("no") % 2 == 0).mean(), even=c("edge").filter(c("no") % 2 == 1).mean()).filter(c("n") >= 4).sort("coach")
    return corr(h["odd"], h["even"]), h.height


@cache
def halftime() -> pl.DataFrame:
    p = pbp().filter(c("play_type").is_in(["run", "pass"]) & c("epa").is_not_null() & c("posteam").is_not_null())
    h = p.filter(c("wp").is_between(0.05, 0.95) & c("game_half").is_in(["Half1", "Half2"]))
    both = pl.concat([h.select("game_id", "game_half", team=c("posteam"), e=c("epa")), h.select("game_id", "game_half", team=c("defteam"), e=-c("epa"))])
    hh = both.group_by("game_id", "team", "game_half").agg(m=c("e").mean()).pivot(on="game_half", index=["game_id", "team"], values="m").drop_nulls()
    hs = pbp().filter((c("game_half") == "Half2") & c("posteam").is_not_null()).group_by("game_id", maintain_order=True).agg(
        h_sd=pl.when(c("posteam") == c("home_team")).then(c("posteam_score") - c("defteam_score")).otherwise(c("defteam_score") - c("posteam_score")).drop_nulls().first())
    g = sched().select("game_id", "season", "week", "home_team", "spread_line", "home_coach", "away_coach")
    hh = hh.join(g, on="game_id").join(hs, on="game_id").drop_nulls(["spread_line", "h_sd"])
    hm = c("team") == c("home_team")
    sgn = pl.when(hm).then(1.0).otherwise(-1.0)
    return hh.with_columns(coach=pl.when(hm).then(c("home_coach")).otherwise(c("away_coach")), d=c("Half2") - c("Half1"), sd=sgn * c("h_sd"), spr=sgn * c("spread_line")).sort("team", "season", "week")


def h161(seasons):
    """Second-half minus first-half EPA margin (score, spread, first half taken out): r from s-1 to s, same coach."""
    hh = halftime()
    b = ols(hh["d"].to_numpy(), hh["sd"].to_numpy().astype(float), hh["spr"].to_numpy().astype(float), hh["Half1"].to_numpy())
    X = np.column_stack([np.ones(hh.height), hh["sd"].to_numpy().astype(float), hh["spr"].to_numpy().astype(float), hh["Half1"].to_numpy()])
    ts = hh.with_columns(adj=pl.Series(hh["d"].to_numpy() - X @ b)).group_by("team", "season").agg(v=c("adj").mean(), coach=c("coach").mode().sort().first())
    j = ts.join(ts.select("team", c("season") - 1, v_n="v", coach_n="coach"), on=["team", "season"])
    j = j.filter((c("coach") == c("coach_n")) & (c("season") + 1).is_in(seasons)).sort("team", "season")
    return corr(j["v"], j["v_n"]), j.height


# ---------------------------------------------------------------- pressure and timing rows
def h155(seasons):
    """Season-to-season pressure-rate r (defense), fast pressures counted as non-pressures, less plain."""
    p = pbp().filter((c("season") >= 2016) & (c("qb_dropback") == 1) & (c("qb_spike").fill_null(0) == 0))
    d = p.select("game_id", "play_id", "season", "defteam", "sack").join(part(), on=["game_id", "play_id"])
    d = d.with_columns(pres=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64))).filter(c("pres").is_not_null())
    q10 = d.filter((c("sack") == 0) & c("time_to_throw").is_not_null()).group_by("season").agg(q=c("time_to_throw").quantile(0.10))
    d = d.join(q10, on="season").with_columns(fast=(c("sack") == 0) & c("time_to_throw").is_not_null() & (c("time_to_throw") < c("q")))
    ts = d.with_columns(trim=pl.when(c("fast")).then(0.0).otherwise(c("pres"))).group_by("defteam", "season").agg(plain=c("pres").mean(), trim=c("trim").mean())
    j = ts.join(ts.select("defteam", c("season") - 1, plain_n="plain", trim_n="trim"), on=["defteam", "season"]).filter((c("season") + 1).is_in(seasons)).sort("defteam", "season")
    return corr(j["trim"], j["trim_n"]) - corr(j["plain"], j["plain_n"]), j.height


SIT = ["qtr", "game_seconds_remaining", "half_seconds_remaining", "score_differential", "down", "ydstogo", "yardline_100"]


def h184(seasons):
    """Time to throw after a roughing call on the defense less before (against a fit on earlier seasons), less
    the same split in games without one."""
    p = pbp().filter(c("season") >= 2016)
    tt = p.join(part().select("game_id", "play_id", "time_to_throw"), on=["game_id", "play_id"]).filter(
        (c("qb_dropback") == 1) & c("time_to_throw").is_not_null() & (c("time_to_throw") > 0) & (c("time_to_throw") < 10)).drop_nulls(SIT)
    res = []
    for s in seasons:
        tr, te = tt.filter(c("season") < s), tt.filter(c("season") == s)
        m = HistGradientBoostingRegressor(max_iter=150, learning_rate=0.08, min_samples_leaf=200, random_state=0).fit(tr.select(SIT).to_numpy(), tr["time_to_throw"].to_numpy())
        res.append(te.select("game_id", "play_id", r=c("time_to_throw") - pl.Series(m.predict(te.select(SIT).to_numpy()))))
    q = p.filter(c("season").is_in(seasons) & c("posteam").is_not_null()).join(pl.concat(res), on=["game_id", "play_id"], how="left")
    q = q.with_columns(ev=((c("penalty") == 1) & (c("penalty_team") == c("defteam")) & (c("penalty_type") == "Roughing the Passer")).fill_null(False).cast(pl.Int32))
    q = q.sort("game_id", "play_id").with_columns(post=((c("ev").cum_sum().over("game_id", "posteam") - c("ev")) >= 1).cast(pl.Int32))
    treated = q.group_by("game_id", "posteam").agg(t=c("post").max()).filter(c("t") == 1)
    cross = q.filter(c("post") == 1).group_by("game_id", "posteam").agg(T=c("game_seconds_remaining").max()).sort("game_id", "posteam")

    def diff(x):
        g = x.filter(c("r").is_not_null()).group_by("game_id", "posteam", "post").agg(m=c("r").mean()).pivot(on="post", index=["game_id", "posteam"], values="m")
        return (g.drop_nulls()["1"] - g.drop_nulls()["0"]).to_numpy()

    dt = diff(q.join(treated.select("game_id", "posteam"), on=["game_id", "posteam"]))
    ctrl = q.group_by("game_id", "posteam").agg(t=c("post").max()).filter(c("t") == 0).select("game_id", "posteam").sort("game_id", "posteam")
    out = q.drop("post").join(ctrl, on=["game_id", "posteam"]).filter(c("r").is_not_null())
    means = []
    for seed in range(200):
        t = ctrl.with_columns(T=pl.Series(np.random.default_rng(seed).choice(cross["T"].to_numpy(), ctrl.height)))
        means.append(diff(out.join(t, on=["game_id", "posteam"]).with_columns(post=(c("game_seconds_remaining") < c("T")).cast(pl.Int32))).mean())
    print(f"   H184 control draws: {dt.mean() - max(means):+.4f} to {dt.mean() - min(means):+.4f}", flush=True)
    return float(dt.mean() - np.mean(means)), len(dt)


# ---------------------------------------------------------------- H407: a backup and the playbook
@cache
def throws() -> pl.DataFrame:
    p = pbp().filter((c("season") >= 2022) & (c("play_type") == "pass") & (c("two_point_attempt") == 0) & c("posteam").is_not_null() & c("epa").is_not_null())
    f = R.table("play/ftn", ["game_id", "play_id", "read_thrown", "season"], first=2022).with_columns(c("play_id").cast(pl.Int64)).drop("season").unique(["game_id", "play_id"])
    return p.rename({"posteam": "team", "passer_player_id": "q"}).join(f, on=["game_id", "play_id"], how="left")


@cache
def health() -> set:
    inj = R.table("player_game/injury", ["gsis_id", "game_id", "report_status"], first=2022).filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id")
    w = R.table("roster_week", ["gsis_id", "game_id", "status"], first=2022).filter(c("status").is_in(["RES", "PUP", "RSN"])).select("gsis_id", "game_id")
    return set(pl.concat([inj, w]).iter_rows())


def h407(seasons):
    """The backup's first-read share less the usual passer's, over the situation, absences weighted by throws."""
    allp = throws().filter(c("q").is_not_null())
    d = allp.filter(c("air_yards").is_not_null() & (c("sack") == 0) & c("season").is_in(seasons))
    text = c("read_thrown").cast(pl.String)
    d = d.with_columns(fr=pl.when(text.is_not_null()).then((text == "1").cast(pl.Float64)))
    keys = [c("down").fill_null(0).cast(pl.String), c("ydstogo").cut([2, 4, 6, 9, 14]).cast(pl.String), c("yardline_100").cut([5, 10, 20, 40, 60, 80]).cast(pl.String),
            c("score_differential").fill_null(0).cut([-15, -9, -4, -1, 0, 3, 8, 14]).cast(pl.String), c("qtr").fill_null(0).cast(pl.String),
            (c("half_seconds_remaining").fill_null(900) <= 120).cast(pl.String)]  # fmt: skip
    d = d.with_columns(*[k.alias(f"k{i}") for i, k in enumerate(keys)]).sort("season", "game_id", "play_id")
    res = np.full(d.height, np.nan)
    X = d.select([f"k{i}" for i in range(6)]).to_dummies().to_numpy().astype(float)
    y, season = d["fr"].to_numpy().astype(float), d["season"].to_numpy()
    for s in np.unique(season):
        m = (season == s) & ~np.isnan(y)
        A = np.column_stack([np.ones(m.sum()), X[m]])
        res[m] = y[m] - A @ np.linalg.lstsq(A, y[m], rcond=None)[0]
    d = d.with_columns(r=pl.Series(res))
    top = allp.filter(c("season").is_in(seasons)).group_by("game_id", "season", "week", "team", "q").len().sort(["len", "q"], descending=[True, False]).group_by("game_id", "team", maintain_order=True).first()
    usual = top.group_by("team", "season", "q").len().filter(c("len") >= 4).sort(["len", "q"], descending=[True, False]).group_by("team", "season", maintain_order=True).first()
    threw = set(allp.select("game_id", "q").iter_rows())
    rows: dict = {}
    for g, t, q, r in d.select("game_id", "team", "q", "r").iter_rows():
        rows.setdefault((t, g), []).append((q, r))
    num = den = 0.0
    n = 0
    hurt = health()
    for t, s, star, _ in usual.sort("team", "season").iter_rows():
        gl = top.filter((c("team") == t) & (c("season") == s))["game_id"].to_list()
        his = [r for g in gl for q, r in rows.get((t, g), []) if q == star and not np.isnan(r)]
        missed = [g for g in gl if (g, star) not in threw and (star, g) in hurt]
        other = [r for g in missed for q, r in rows.get((t, g), []) if q != star and not np.isnan(r)]
        if his and other:
            w = len(other) * len(his) / (len(other) + len(his))
            num += w * (np.mean(other) - np.mean(his))
            den += w
            n += 1
    return float(100 * num / den), n


# ---------------------------------------------------------------- H357: the run and a strong inside tackle
def h357(seasons):
    """Runs around the end, the best inside tackle on less off (points), tackle-season cells."""
    p = pbp().filter(c("season").is_between(min(seasons) - 1, max(seasons)) & c("play_type").is_in(["run", "pass"]) & (c("two_point_attempt") == 0) & c("posteam").is_not_null() & c("epa").is_not_null())
    runs = p.filter((c("play_type") == "run") & c("season").is_in(seasons)).join(part().select("game_id", "play_id", box="defenders_in_box"), on=["game_id", "play_id"], how="left")
    runs = runs.filter((c("qb_scramble") != 1) & c("box").is_not_null()).with_columns(
        out=(c("run_gap") == "end").fill_null(False).cast(pl.Float64),
        cell=pl.concat_str([c("down"), c("ydstogo").clip(1, 12) // 2, c("yardline_100") // 20, c("box").clip(5, 9)], separator="_"))
    pf = R.table("player_play/on_field", ["game_id", "play_id", "side", "gsis_id", "position", "season"], first=min(seasons) - 1)
    O = pf.filter(c("side") == "defense").with_columns(c("play_id").cast(pl.Int64)).unique(["game_id", "play_id", "gsis_id"])
    keys = ["game_id", "play_id"]
    ran = p.filter(c("play_type") == "run")
    O = O.drop("season").join(ran.select(*keys, "season", "defteam"), on=keys)
    T_ = pl.concat([ran.select(*keys, gsis_id=k) for k in ("tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id")]).drop_nulls().unique().with_columns(tfl=pl.lit(1.0))
    O = O.join(T_, on=[*keys, "gsis_id"], how="left").with_columns(c("tfl").fill_null(0.0))
    SN = O.filter(c("season").is_in(seasons)).group_by("gsis_id", "season", "defteam").agg(n=pl.len(), pos=c("position").drop_nulls().mode().sort().first())
    TOT = O.group_by("gsis_id", "season").agg(m=pl.len()).filter(c("m") >= 200)
    V = R.facts("interim/war_run_value/values_succ.parquet", ["pid", "season", "value", "side", "reader"], year="season")
    V = V.filter((c("side") == "d") & (c("reader") == "chosen") & (c("season") < NEW)).select(gsis_id="pid", season=c("season").cast(pl.Int32), v="value")
    V = V.unique(["gsis_id", "season"]).join(TOT, on=["gsis_id", "season"])
    T = SN.filter(c("pos").is_in(["DT", "NT"]) & (c("n") >= 150)).join(V.select("gsis_id", season=c("season") + 1, v="v"), on=["gsis_id", "season"])
    best = T.sort("v", descending=True).unique(["season", "defteam"], keep="first", maintain_order=True).select("season", "defteam", star="gsis_id")
    on = O.join(best, left_on=["season", "defteam", "gsis_id"], right_on=["season", "defteam", "star"]).select(*keys, star="gsis_id", on=pl.lit(1.0))
    d = runs.join(best, on=["season", "defteam"]).join(on, on=[*keys, "star"], how="left").with_columns(c("on").fill_null(0.0))
    kt = ["season", "defteam"]
    d = d.filter((c("on").sum().over("star", *kt) >= 50) & ((1 - c("on")).sum().over("star", *kt) >= 50))
    g = d.group_by("star", *kt, "cell").agg(n1=c("on").sum(), n0=(1 - c("on")).sum(), s1=(c("out") * c("on")).sum(), s0=(c("out") * (1 - c("on"))).sum()).filter((c("n1") > 0) & (c("n0") > 0))
    w = g.with_columns(w=c("n1") * c("n0") / (c("n1") + c("n0"))).with_columns(wd=c("w") * (c("s1") / c("n1") - c("s0") / c("n0")))
    return float(100 * w["wd"].sum() / w["w"].sum()), w.select("star", "season").unique().height


def h416(seasons):
    from chains import h416 as run

    return run(seasons)


def h335(seasons):
    from n30 import h335 as run

    return run(seasons)


def h336(seasons):
    from n30 import h336 as run

    return run(seasons)


ROWS = {
    # id: (function, seasons of the first result, first result as published, keeps its lean if above(+1)/below(-1) 0)
    "H407": (h407, range(2022, 2025), 2.3, 1),
    "H335": (h335, range(2016, 2025), 2.795, 1),
    "H336": (h336, range(2022, 2025), 1.758, 1),
    "H357": (h357, range(2017, 2025), -0.59, -1),
    "H416": (h416, range(2016, 2025), 0.0022, 1),
    "H161": (h161, range(2007, 2025), 0.070, 1),
    "H155": (h155, range(2017, 2025), 0.009, 1),
    "H184": (h184, range(2017, 2025), -0.018, -1),
    "I87": (i87, range(2006, 2025), -0.57, -1),
    "I681": (i681, range(2013, 2025), 0.30, 1),
    "I193": (i193, range(2007, 2025), 0.26, 1),
    "I1077": (i1077, range(2010, 2025), 0.15, 1),
}


if __name__ == "__main__":
    mode = sys.argv[1]
    only = sys.argv[2:]
    if (mode == "old") != (R.MODE == "old"):
        sys.exit("`old` runs with CC_NEW=old; `new` with CC_NEW=2024 or 2025")
    for name, (fn, old, first, sign) in ROWS.items():
        if only and name not in only:
            continue
        if mode == "old":
            seasons = list(old)
            v, n = fn(seasons)
            extra = f"  (split-half r {i1077_halves()[0]:+.3f})" if name == "I1077" else ""
            print(f"{name}: old {v:+.4f} on {n} cases; first result {first:+}{extra}", flush=True)
        else:
            v, n = fn([NEW])
            print(f"{name}: {NEW} alone {v:+.4f} on {n} cases; keeps its lean: {'yes' if v * sign > 0 else 'no'}", flush=True)
