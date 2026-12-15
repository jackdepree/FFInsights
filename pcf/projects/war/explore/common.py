# ruff: noqa: E501, E702, E731, I001
"""WAR's shared exploration pieces: the plays with who was on the field, the ridge plus-minus (with an
optional prior and several seasons pooled), VOE's values per player-season, and WAR v0.

Regular seasons 2016-2024 only; the 2025 vault's files are never opened. Callers run seal() first.
"""

import glob
from pathlib import Path

import numpy as np
import polars as pl
import scipy.sparse as sp
from sklearn.linear_model import Ridge

from pcf.config import get_config

c = pl.col
RAW = str(get_config().zone("raw") / "nflverse") + "/"
VOE_RUN = get_config().zone("outputs") / "voe" / "1ac8bb36ae324e7fb24a2ab84b54a9e6" / "history.parquet"
SEASONS = list(range(2016, 2025))
FR = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX"}
COARSE = {"QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE", "T": "OL", "G": "OL", "C": "OL", "OT": "OL", "OG": "OL", "OL": "OL",
          "DE": "DL", "DT": "DL", "NT": "DL", "DL": "DL", "OLB": "LB", "ILB": "LB", "MLB": "LB", "LB": "LB", "CB": "DB", "DB": "DB", "FS": "DB", "SS": "DB", "S": "DB"}  # fmt: skip
GROUPS = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]
LAM = 10000  # the first look's choice (odd weeks scoring even weeks)
PPW = 35.5  # points a win costs (the first look)
SIT = ["down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "wp"]
CACHE = get_config().zone("interim") / "war"
CACHE.mkdir(parents=True, exist_ok=True)


def load():
    """(pbp, plays, on): every regular-season play; pass and run plays with all 22 known; one row per player-play."""
    f = CACHE / "plays.parquet"
    if f.exists():
        return pl.read_parquet(CACHE / "pbp.parquet"), pl.read_parquet(f), pl.read_parquet(CACHE / "on.parquet")
    pbp = pl.scan_parquet(RAW + "pbp/season=*/*.parquet").filter(c("season").is_between(2016, 2024) & (c("season_type") == "REG")).select(
        "game_id", "play_id", "season", "week", "posteam", "defteam", "home_team", "play_type", "epa", "success", "two_point_attempt", *SIT,
        "kicker_player_id", "punter_player_id", "field_goal_attempt", "extra_point_attempt", "punt_attempt").collect()
    pbp = pbp.with_columns(c("posteam").replace(FR), c("defteam").replace(FR), c("home_team").replace(FR), c("season").cast(pl.Int32), c("week").cast(pl.Int32), c("play_id").cast(pl.Int64))
    PF = [f for s in SEASONS for f in glob.glob(RAW + f"participation/season={s}/*.parquet")]
    part = pl.concat([pl.scan_parquet(x).select("nflverse_game_id", c("play_id").cast(pl.Int64), "offense_players", "defense_players").collect() for x in PF])
    part = part.filter(c("nflverse_game_id").str.slice(0, 4).cast(pl.Int32) <= 2024).rename({"nflverse_game_id": "game_id"})
    plays = pbp.filter(c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0) & c("epa").is_not_null() & c("epa").is_not_nan())
    plays = plays.join(part, on=["game_id", "play_id"]).filter((c("offense_players").str.len_chars() > 0) & (c("defense_players").str.len_chars() > 0)).with_row_index("row")
    ros = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024)).select("season", "gsis_id", "position").collect()
    ros = ros.with_columns(c("season").cast(pl.Int32), grp=c("position").replace_strict(COARSE, default=None)).filter(c("grp").is_not_null())
    pos = ros.group_by("gsis_id", "season").agg(c("grp").mode().first())
    pos_any = ros.group_by("gsis_id").agg(c("grp").mode().first().alias("grp_any"))
    parts = []
    for side, col, team in (("o", "offense_players", "posteam"), ("d", "defense_players", "defteam")):
        x = plays.select("row", "season", "week", "game_id", team, pid=c(col).str.split(";")).explode("pid").rename({team: "team"}).filter(c("pid").str.len_chars() > 0)
        parts.append(x.with_columns(side=pl.lit(side)))
    on = pl.concat(parts).join(pos, left_on=["pid", "season"], right_on=["gsis_id", "season"], how="left").join(pos_any, left_on="pid", right_on="gsis_id", how="left")
    on = on.with_columns(grp=pl.coalesce("grp", "grp_any")).drop("grp_any")
    plays = plays.drop("offense_players", "defense_players")
    pbp.write_parquet(CACHE / "pbp.parquet"); plays.write_parquet(f); on.write_parquet(CACHE / "on.parquet")
    return pbp, plays, on


def fit(plays, on, seasons, weeks=None, y_add=None, lam=LAM, prior=None):
    """Ridge plus-minus over the given seasons pooled. prior: frame (pid, side, prior) in value units
    (EPA a play added on offense, prevented on defense); the fit shrinks toward it instead of zero."""
    p = plays.filter(c("season").is_in(seasons))
    if weeks is not None:
        p = p.filter(c("week").is_in(weeks))
    rows = p["row"].to_numpy()
    pos_of = np.full(int(plays["row"].max()) + 1, -1)
    pos_of[rows] = np.arange(len(rows))
    o = on.filter(c("season").is_in(seasons)).filter(c("row").is_in(rows))
    keys = (o["side"] + ":" + o["pid"]).to_numpy()
    cols, j = np.unique(keys, return_inverse=True)
    i = pos_of[o["row"].to_numpy()]
    X = sp.csr_matrix((np.ones(len(i)), (i, j)), shape=(len(rows), len(cols)))
    y = p["epa"].to_numpy().astype(float).copy()
    if y_add is not None:
        y = y + y_add(p, o, pos_of)
    side = np.array([k[0] for k in cols]); pid = np.array([k[2:] for k in cols])
    b0 = np.zeros(len(cols))
    if prior is not None:
        pr = pl.DataFrame({"pid": pid, "side": side}).join(prior, on=["pid", "side"], how="left")["prior"].fill_null(0).to_numpy()
        b0 = np.where(side == "o", pr, -pr)
        y = y - X @ b0
    m = Ridge(alpha=lam, fit_intercept=True, solver="sparse_cg", tol=1e-6, max_iter=5000).fit(X, y)
    coef = m.coef_ + b0
    val = np.where(side == "o", coef, -coef)
    n = np.asarray(X.sum(axis=0)).ravel()
    return pl.DataFrame({"pid": pid, "side": side, "value": val, "plays": n.astype(int)})


def voe_values(on):
    """VOE's credited jobs per player-season: EPA total over his position group (points x chances), and
    per play on the field. Coverage included (published, not summed by VOE)."""
    h = pl.scan_parquet(VOE_RUN).filter(c("season").is_between(2016, 2024) & c("job").is_in(["qb", "back", "receiver", "rush", "run_d", "cover"])).collect()
    h = h.with_columns(tot=c("points") * c("chances"), side=pl.when(c("job").is_in(["qb", "back", "receiver"])).then(pl.lit("o")).otherwise(pl.lit("d")))
    v = h.group_by("gsis_id", "season", "side").agg(own=c("tot").sum(), own_ship=c("tot").filter(c("job") != "cover").sum()).rename({"gsis_id": "pid"})
    n = on.group_by("pid", "season", "side").agg(plays=pl.len(), team=c("team").mode().first(), grp=c("grp").first())
    return n.join(v, on=["pid", "season", "side"], how="left").with_columns(c("own").fill_null(0), c("own_ship").fill_null(0))


def war_v0(plays, on):
    """WAR v0 per player-season: credited jobs plus a share of the unit (the team-side's EPA beyond its
    credited jobs, split by plays on the field), over replacement; points and wins."""
    v = voe_values(on)
    lg = plays.group_by("season").agg(mu=c("epa").mean())
    off = plays.join(lg, on="season").group_by("posteam", "season").agg(teamtot=(c("epa") - c("mu")).sum()).rename({"posteam": "team"}).with_columns(side=pl.lit("o"))
    de = plays.join(lg, on="season").group_by("defteam", "season").agg(teamtot=-(c("epa") - c("mu")).sum()).rename({"defteam": "team"}).with_columns(side=pl.lit("d"))
    tp = on.group_by("pid", "season", "side", "team").agg(n=pl.len())
    own_t = tp.join(v.select("pid", "season", "side", "own", "plays"), on=["pid", "season", "side"]).with_columns(own_here=c("own") * c("n") / c("plays"))
    resid = pl.concat([off, de]).join(own_t.group_by("team", "season", "side").agg(credited=c("own_here").sum(), alln=c("n").sum()), on=["team", "season", "side"])
    resid = resid.with_columns(unit=c("teamtot") - c("credited"))
    us = tp.join(resid.select("team", "season", "side", "unit", "alln"), on=["team", "season", "side"]).with_columns(ushare=c("unit") * c("n") / c("alln"))
    us = us.group_by("pid", "season", "side").agg(c("ushare").sum())
    w = v.join(us, on=["pid", "season", "side"], how="left").with_columns(c("ushare").fill_null(0))
    w = w.with_columns(rate=(c("own") + c("ushare")) / c("plays"), rate_own=c("own") / c("plays"))
    repl = w.filter(c("plays").is_between(100, 400)).group_by("season", "grp").agg(repl=c("rate").quantile(0.25))
    w = w.join(repl, on=["season", "grp"], how="left").with_columns(pts=(c("rate") - c("repl")) * c("plays"))
    return w.with_columns(wins=c("pts") / PPW), resid


def team_seasons(plays):
    sched = pl.scan_parquet(RAW + "schedules/games.parquet").filter(c("season").is_between(2016, 2024) & (c("game_type") == "REG")).collect()
    sched = sched.with_columns(c("home_team").replace(FR), c("away_team").replace(FR))
    tg = pl.concat([sched.select("season", "game_id", "week", team="home_team", pf="home_score", pa="away_score"),
                    sched.select("season", "game_id", "week", team="away_team", pf="away_score", pa="home_score")]).with_columns(margin=c("pf") - c("pa"))
    ts = tg.group_by("team", "season").agg(margin=c("margin").mean(), g=pl.len())
    oe = plays.group_by("posteam", "season").agg(off=c("epa").mean()).rename({"posteam": "team"})
    de = plays.group_by("defteam", "season").agg(dfn=-c("epa").mean()).rename({"defteam": "team"})
    return ts.join(oe, on=["team", "season"]).join(de, on=["team", "season"]).with_columns(c("season").cast(pl.Int32)), tg


def out(*a):
    print(*a, flush=True)


def ci(x):
    return float(np.percentile(x, 5)), float(np.percentile(x, 95))


def ensure(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    return path
