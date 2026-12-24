# ruff: noqa: E501
"""Shared loading and statistics for the pass map's tests.

2025 and 2026 are never loaded: every reader here is limited to seasons <= LAST (2024).
Run scripts from pcf/ with PYTHONPATH=<worktree>/pcf/src; data comes from the main checkout.
"""

from __future__ import annotations

import glob
import os
import sys
from pathlib import Path

DATA = Path(os.environ.setdefault("PCF_DATA_DIR", "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data"))

import numpy as np
import polars as pl

from pcf.data.gateway import TableSource

LAST = 2024
CACHE = DATA / "interim" / "pass-map-tests"
c = pl.col
FRANCHISE = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX", "WSH": "WAS"}
RNG = np.random.default_rng(20261223)

PBP_COLS = [
    "game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "home_team", "play_type",
    "down", "ydstogo", "yardline_100", "qtr", "game_seconds_remaining", "half_seconds_remaining",
    "score_differential", "wp", "two_point_attempt", "qb_spike", "qb_kneel", "qb_dropback", "qb_scramble",
    "sack", "complete_pass", "incomplete_pass", "interception", "pass_attempt", "rush_attempt", "air_yards",
    "yards_after_catch", "yards_gained", "epa", "cpoe", "cp", "pass_location", "shotgun", "no_huddle",
    "passer_id", "passer_player_id", "passer_player_name", "receiver_player_id", "receiver_player_name",
    "rusher_player_id", "rusher_player_name", "fumble", "fumble_lost", "first_down", "third_down_converted",
    "fourth_down_converted", "fourth_down_failed", "qb_hit",
]  # fmt: skip
FTN_COLS = [
    "game_id", "play_id", "starting_hash", "qb_location", "n_offense_backfield", "n_defense_box", "is_motion",
    "is_play_action", "is_screen_pass", "is_rpo", "is_qb_out_of_pocket", "is_interception_worthy",
    "is_throw_away", "read_thrown", "is_catchable_ball", "is_contested_ball", "is_drop", "n_blitzers",
    "n_pass_rushers",
]  # fmt: skip
PART_COLS = [
    "game_id", "play_id", "offense_formation", "offense_players", "defense_players", "number_of_pass_rushers",
    "time_to_throw", "was_pressure", "defense_man_zone_type", "defense_coverage_type",
]  # fmt: skip


def _table(part: str, seasons, cols):
    seasons = [s for s in seasons if s <= LAST]
    src = TableSource(seasons=seasons)
    d = src.part("play", part)
    d = d.lazy() if isinstance(d, pl.DataFrame) else d
    have = d.collect_schema().names()
    d = d.filter(c("season").is_in(seasons)) if "season" in have else d
    d = d.select([x for x in cols if x in have]).collect()
    return d.with_columns(c("play_id").cast(pl.Int64))


def pbp(seasons=range(2006, LAST + 1), regular=True) -> pl.DataFrame:
    d = _table("pbp", seasons, PBP_COLS)
    if regular:
        d = d.filter(c("season_type") == "REG")
    assert d["season"].max() <= LAST
    return d.with_columns(
        c("posteam").replace(FRANCHISE), c("defteam").replace(FRANCHISE), c("home_team").replace(FRANCHISE)
    )


def ftn(seasons=range(2022, LAST + 1)) -> pl.DataFrame:
    d = _table("ftn", [s for s in seasons if s >= 2022], FTN_COLS)
    return d.with_columns(c("read_thrown").str.strip_chars(), c("qb_location").str.strip_chars())


def participation(seasons=range(2016, LAST + 1)) -> pl.DataFrame:
    d = _table("participation", [s for s in seasons if s >= 2016], PART_COLS)
    blank = lambda x: pl.when((c(x).str.strip_chars() == "") | (c(x) == "NaN")).then(None).otherwise(c(x))  # noqa: E731
    return d.with_columns(blank("defense_man_zone_type").alias("defense_man_zone_type"),
                          blank("defense_coverage_type").alias("defense_coverage_type"),
                          blank("offense_formation").alias("offense_formation"))


def dropbacks(seasons=range(2006, LAST + 1)) -> pl.DataFrame:
    """Regular-season dropbacks (throws, sacks, scrambles). No spikes, kneels, two-point tries or
    plays called back by penalty. `passer` is the QB (the scrambler on scrambles)."""
    d = pbp(seasons).filter(
        c("qb_dropback") == 1, c("play_type").is_in(["pass", "run"]), c("two_point_attempt").fill_null(0) == 0,
        c("qb_spike").fill_null(0) == 0, c("qb_kneel").fill_null(0) == 0, c("epa").is_not_null(), c("down").is_not_null())
    d = d.with_columns(
        pl.coalesce("passer_id", "passer_player_id", "rusher_player_id").alias("qb"),
        ((c("sack") == 0) & (c("qb_scramble") == 0)).alias("thrown"))
    if max(seasons) >= 2016:
        d = d.join(participation(seasons), on=["game_id", "play_id"], how="left")
        # A sack counts as a pressure in every season (2022's charting leaves it empty on sacks).
        d = d.with_columns(pl.when(c("season") < 2016).then(None).when(c("sack") == 1).then(1.0)
                           .otherwise(c("was_pressure").cast(pl.Float64)).alias("pressure"),
                           c("number_of_pass_rushers").cast(pl.Float64).alias("rushers"))
        d = d.with_columns(pl.when((c("rushers") < 2) | (c("rushers") > 9)).then(None).otherwise(c("rushers")).alias("rushers"))
    if max(seasons) >= 2022:
        d = d.join(ftn(seasons), on=["game_id", "play_id"], how="left")
    return d.sort("season", "game_id", "play_id")


def staff() -> pl.DataFrame:
    """Each team-season's opening head coach and coordinators (2006 on), and whether they changed midseason."""
    d = pl.read_parquet(DATA / "interim" / "coordinators" / "coordinators.parquet").filter(c("season") <= LAST)
    clean = lambda x: pl.when(c(x).is_in(["NaN", "nan", ""])).then(None).otherwise(c(x))  # noqa: E731
    return d.with_columns(c("team").replace(FRANCHISE), *[clean(x).alias(x) for x in ("hc_open", "oc_open", "dc_open")])


def raw(folder: str, seasons) -> pl.DataFrame:
    """Raw nflverse season partitions, seasons <= LAST only (never opens a later file)."""
    parts = []
    for s in seasons:
        if s <= LAST:
            for f in glob.glob(str(DATA / "raw" / "nflverse" / folder / f"season={s}" / "*.parquet")):
                parts.append(pl.read_parquet(f))
    return pl.concat(parts, how="diagonal_relaxed")


def codes(s) -> np.ndarray:
    """Integer codes of a column (or list of columns as tuples) for grouping."""
    _, inv = np.unique(np.asarray(s, dtype=str), return_inverse=True)
    return inv


def boot_ratio(num, den, g, b=1000):
    """90% interval of sum(num)/sum(den), resampling the groups in g."""
    n = g.max() + 1
    a, d = np.bincount(g, num, n), np.bincount(g, den, n)
    idx = RNG.integers(0, n, (b, n))
    r = a[idx].sum(1) / d[idx].sum(1)
    return tuple(np.percentile(r, [5, 95]))


def boot_stat(fn, groups, b=1000):
    """90% interval of fn(row indices), resampling whole groups (games, QBs, callers)."""
    groups = codes(groups)
    order = np.argsort(groups, kind="stable")
    rows = np.split(order, np.flatnonzero(np.diff(groups[order])) + 1)
    out = []
    for _ in range(b):
        take = np.concatenate([rows[i] for i in RNG.integers(0, len(rows), len(rows))])
        v = fn(take)
        if np.isfinite(v):
            out.append(v)
    return tuple(np.percentile(out, [5, 95]))


def corr(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 5 or x[ok].std() == 0 or y[ok].std() == 0:
        return np.nan
    return float(np.corrcoef(x[ok], y[ok])[0, 1])


def ridge(x, y, lam, w=None):
    """Ridge coefficients with an unpenalised intercept (column 0 of x must be ones)."""
    w = np.ones(len(y)) if w is None else w
    a = (x * w[:, None]).T @ x
    p = np.full(x.shape[1], lam)
    p[0] = 0.0
    a[np.diag_indices_from(a)] += p
    return np.linalg.solve(a, (x * w[:, None]).T @ y)


def say(*a):
    print(*a, flush=True)
    sys.stdout.flush()
