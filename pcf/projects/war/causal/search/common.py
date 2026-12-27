# ruff: noqa: E501
"""Plays 2015-2024 with their situation, and helpers shared by the three tests. Needs PCF_DATA_DIR."""
import glob
import os

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

D = os.environ["PCF_DATA_DIR"]
YEARS = range(2016, 2025)
SIT = ["down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "half_seconds_remaining", "posteam_timeouts_remaining", "shotgun", "no_huddle", "n_rb", "n_te", "n_wr", "box", "is_run", "def_prior", "qb_prior"]


def one(kind, y):
    return glob.glob(f"{D}/raw/nflverse/{kind}/season={y}/*.parquet")[0]


def pbp():
    cols = ["season", "season_type", "week", "game_id", "play_id", "posteam", "defteam", "home_team", "play_type", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "half_seconds_remaining", "posteam_timeouts_remaining", "shotgun", "no_huddle", "qb_dropback", "qb_scramble", "qb_kneel", "qb_spike", "xpass", "epa", "yards_gained", "rusher_player_id", "receiver_player_id", "passer_player_id", "two_point_attempt",
            "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id", "solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id", "tackle_with_assist_1_player_id", "success"]
    d = pl.concat([pl.read_parquet(one("pbp", y), columns=cols).with_columns(pl.col("season", "play_id", "week").cast(pl.Int64)) for y in range(2015, 2025)], how="vertical_relaxed")
    return d.filter((pl.col("season_type") == "REG") & pl.col("play_type").is_in(["run", "pass"]) & (pl.col("qb_kneel") == 0) & (pl.col("qb_spike") == 0) & pl.col("down").is_not_null() & pl.col("epa").is_not_null() & (pl.col("two_point_attempt").fill_null(0) == 0))


def participation():
    cols = ["nflverse_game_id", "play_id", "offense_personnel", "offense_players", "defense_players", "defense_personnel", "defenders_in_box", "was_pressure"]
    d = pl.concat([pl.read_parquet(one("participation", y), columns=cols).with_columns(pl.col("play_id").cast(pl.Int64), pl.col("defenders_in_box").cast(pl.Float64), pl.col("was_pressure").cast(pl.Float64)) for y in YEARS], how="vertical_relaxed")
    return d.rename({"nflverse_game_id": "game_id"})


def rosters():
    d = pl.concat([pl.read_parquet(one("rosters", y), columns=["season", "gsis_id", "position", "depth_chart_position", "full_name"]).with_columns(pl.col("season").cast(pl.Int64)) for y in YEARS], how="vertical_relaxed")
    return d.drop_nulls("gsis_id").sort("season", "gsis_id").unique(["season", "gsis_id"], keep="first", maintain_order=True)


def _prior(p, team_col, filt, name):
    """A unit's points a play before this game: earlier weeks this season plus the season before, pulled to 0."""
    g = p.filter(filt).group_by("season", team_col, "week").agg(s=pl.col("epa").sum(), n=pl.len()).sort("season", team_col, "week")
    last = g.group_by("season", team_col).agg(ls=pl.col("s").sum(), ln=pl.col("n").sum()).with_columns(pl.col("season") + 1)
    g = g.with_columns(cs=pl.col("s").cum_sum().over("season", team_col) - pl.col("s"), cn=pl.col("n").cum_sum().over("season", team_col) - pl.col("n"))
    g = g.join(last, on=["season", team_col], how="left").with_columns(pl.col("ls", "ln").fill_null(0))
    # last season counts as at most 200 plays; 100 plays of average added
    w = pl.min_horizontal(pl.col("ln"), 200)
    return g.select("season", team_col, "week", ((pl.col("cs") + pl.col("ls") / pl.max_horizontal(pl.col("ln"), 1) * w) / (pl.col("cn") + w + 100)).alias(name))


def plays():
    p = pbp()
    dp = _prior(p, "defteam", pl.lit(True), "def_prior")
    qp = _prior(p.drop_nulls("passer_player_id"), "passer_player_id", pl.col("qb_dropback") == 1, "qb_prior")
    p = p.join(dp, on=["season", "defteam", "week"], how="left").join(qp, on=["season", "passer_player_id", "week"], how="left")
    # on runs, the passer is the team's passer in that game
    p = p.with_columns(pl.col("qb_prior").fill_null(pl.col("qb_prior").mean().over("game_id", "posteam")))
    p = p.join(participation(), on=["game_id", "play_id"], how="left")
    per = pl.col("offense_personnel").fill_null("")
    p = p.with_columns(n_rb=per.str.extract(r"(\d+) RB").cast(pl.Float64), n_te=per.str.extract(r"(\d+) TE").cast(pl.Float64), n_wr=per.str.extract(r"(\d+) WR").cast(pl.Float64), box=pl.col("defenders_in_box"), is_run=((pl.col("play_type") == "run") & (pl.col("qb_scramble") == 0)).cast(pl.Float64))
    return p.filter(pl.col("season") >= 2016)


def matrix(x, cols=SIT):
    return x.select([pl.col(c).cast(pl.Float64) for c in cols]).to_numpy()


def cross_fit(X, y, groups, classify=False, iters=200, leaf=200, depth=4):
    out = np.zeros(len(y))
    cls = HistGradientBoostingClassifier if classify else HistGradientBoostingRegressor
    for tr, te in GroupKFold(5).split(X, y, groups):
        m = cls(max_depth=depth, learning_rate=0.03, max_iter=iters, min_samples_leaf=leaf, random_state=1, early_stopping=False).fit(X[tr], y[tr])
        out[te] = m.predict_proba(X[te])[:, 1] if classify else m.predict(X[te])
    return out
