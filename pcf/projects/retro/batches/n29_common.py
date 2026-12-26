# ruff: noqa: E501
"""Night batch N29: shared loading. Rules: N29_bets.md (committed first). Run from pcf/ with PYTHONPATH=src and
PCF_DATA_DIR pointing at the main checkout's data (reads only). No season past 2024 is read."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from n17_common import LAST, Out, c, data_dir  # noqa: E402,F401  (imports seal())

from pcf.composites.player_opportunity import model as M  # noqa: E402

SEED = 20261226
COPIES = 19

PBP = [
    "game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "home_team", "home_coach", "away_coach",
    "passer_id", "passer_player_id", "receiver_player_id", "rusher_player_id", "complete_pass", "pass_attempt", "sack",
    "qb_spike", "two_point_attempt", "air_yards", "yards_after_catch", "receiving_yards", "yards_gained", "epa",
    "qb_dropback", "down", "ydstogo", "yardline_100", "score_differential", "half_seconds_remaining", "shotgun",
    "no_huddle", "pass_location", "rush_attempt",
]  # fmt: skip
FRANCHISE = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX", "WSH": "WAS"}


def seasons_table(table: str, part: str, seasons, cols=None) -> pl.DataFrame:
    d = data_dir() / "tables" / table / part
    seasons = [s for s in seasons if s <= LAST]
    frames = []
    for s in seasons:
        p = d / f"season={s}" / "data.parquet"
        if not p.exists():
            continue
        f = pl.scan_parquet(p)
        if cols:
            have = f.collect_schema().names()
            f = f.select([x for x in cols if x in have])
        frames.append(f.collect())
    return pl.concat(frames, how="diagonal_relaxed")


def pbp(first: int = 2006) -> pl.DataFrame:
    """Regular-season plays with `passer` (the dropback's passer), franchise codes current."""
    d = seasons_table("play", "pbp", range(first, LAST + 1), PBP)
    d = d.filter((c("season_type") == "REG") & (c("two_point_attempt").fill_null(0) == 0))
    d = d.with_columns(
        c("posteam").replace(FRANCHISE), c("defteam").replace(FRANCHISE), c("home_team").replace(FRANCHISE),
        c("play_id").cast(pl.Int64), passer=pl.coalesce("passer_id", "passer_player_id"),
    )  # fmt: skip
    return d.with_columns(
        coach=pl.when(c("posteam") == c("home_team"))
        .then(c("home_coach"))
        .otherwise(c("away_coach"))
    )


def throws(d: pl.DataFrame) -> pl.DataFrame:
    """Pass attempts that are throws: no sacks, no spikes."""
    return d.filter(
        (c("pass_attempt") == 1) & (c("sack").fill_null(0) == 0) & (c("qb_spike").fill_null(0) == 0)
    )


def roster() -> pl.DataFrame:
    return seasons_table(
        "player_game",
        "roster",
        range(2009, LAST + 1),
        ["gsis_id", "game_id", "season", "week", "team", "position", "full_name", "years_exp"],
    )


def positions(r: pl.DataFrame) -> pl.DataFrame:
    """gsis_id, season, pos (RB, WR, TE, QB, other), his most common listing."""
    x = r.with_columns(pos=c("position").replace({"FB": "RB", "HB": "RB"}))
    return (
        x.group_by("gsis_id", "season", "pos")
        .agg(n=pl.len(), yrs=c("years_exp").max())
        .sort(["gsis_id", "season", "n", "pos"], descending=[False, False, True, False])
        .group_by("gsis_id", "season", maintain_order=True)
        .first()
        .drop("n")
    )


def names(r: pl.DataFrame) -> dict:
    return dict(
        r.sort("season").unique("gsis_id", keep="last").select("gsis_id", "full_name").iter_rows()
    )


def coaches() -> pl.DataFrame:
    """team, season, hc (opening head coach), caller (the opening offensive coordinator, else the head coach)."""
    x = pl.read_parquet(data_dir() / "interim" / "coordinators" / "coordinators.parquet").filter(
        c("season") <= LAST
    )
    return x.select(
        c("team").replace(FRANCHISE),
        "season",
        hc="hc_open",
        caller=pl.coalesce("oc_open", "hc_open"),
    )


def corr(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 4 or x.std() == 0 or y.std() == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def boot(stat, cluster, draws: int = 2000, seed: int = SEED) -> tuple[float, float]:
    """90% interval of `stat(row indices)` from resampling whole clusters."""
    u, inv = np.unique(np.asarray(cluster), return_inverse=True)
    rows = [np.flatnonzero(inv == i) for i in range(len(u))]
    rng = np.random.default_rng(seed)
    out = [
        stat(np.concatenate([rows[i] for i in rng.integers(0, len(u), len(u))]))
        for _ in range(draws)
    ]
    lo, hi = np.nanquantile(out, [0.05, 0.95])
    return float(lo), float(hi)


def r_txt(x, y, cluster) -> str:
    x, y = np.asarray(x, float), np.asarray(y, float)
    lo, hi = boot(lambda i: corr(x[i], y[i]), cluster)
    return f"r {corr(x, y):+.3f} (90% {lo:+.3f} to {hi:+.3f}, n={len(x)})"


def gain(ea, eb, cluster, season, seed: int = SEED):
    """Share of b's loss that a removes (positive: a better), 90% interval (clusters resampled), per season."""
    ea, eb, cluster, season = (np.asarray(v) for v in (ea, eb, cluster, season))
    g, lo, hi = M.gain(ea, eb, cluster, seed)
    return g, lo, hi, M.by_season(ea, eb, season)


def txt(g) -> str:
    return f"{100 * g[0]:+.2f}% (90% {100 * g[1]:+.2f} to {100 * g[2]:+.2f})"


def seas(by: dict) -> str:
    return (
        " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in sorted(by.items()))
        + f"  ({sum(v > 0 for v in by.values())} of {len(by)} positive)"
    )


def keep(out: Out, test: str, g) -> None:
    out.season(test, {s: 100 * v for s, v in g[3].items()})
