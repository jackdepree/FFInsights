# ruff: noqa: E501
"""The run page's tests: shared loading. Rules: RP_rules.md (committed first). Run from pcf/ with PYTHONPATH=src and
PCF_DATA_DIR pointing at the main checkout's data (reads only). No season past 2024 is read."""

from __future__ import annotations

import os
import sys
from functools import cache
from pathlib import Path

import numpy as np
import polars as pl

from pcf.data.clean import personnel
from pcf.validation import attribution as A

HERE = Path(__file__).resolve().parent
D = Path(os.environ["PCF_DATA_DIR"])
RAW = D / "raw" / "nflverse"
LAST = 2024
SEED = 20261226
c = pl.col
FRANCHISE = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX", "WSH": "WAS"}
OL = ["T", "G", "C", "OT", "OG", "OL"]
BACKS = ["RB", "FB", "HB"]


def raw(name: str, season: int, cols=None) -> pl.DataFrame:
    if season > LAST:
        raise ValueError("2025 is the vault")
    f = sorted((RAW / name / f"season={season}").glob("*.parquet"))[0]
    return pl.read_parquet(f, columns=cols)


def franchise(col: str) -> pl.Expr:
    return c(col).replace(FRANCHISE)


@cache
def rosters(season: int) -> pl.DataFrame:
    return (
        raw("rosters", season, ["gsis_id", "position", "full_name", "team"])
        .drop_nulls("gsis_id")
        .unique("gsis_id", maintain_order=True)
    )


PBP = ["game_id", "play_id", "season", "season_type", "week", "posteam", "defteam", "play_type", "yards_gained", "down",
       "ydstogo", "yardline_100", "shotgun", "two_point_attempt", "aborted_play", "qb_kneel", "qb_spike", "qb_scramble",
       "rusher_player_id", "passer_player_id", "run_location", "run_gap", "epa", "qb_dropback", "air_yards"]  # fmt: skip


@cache
def pbp(season: int) -> pl.DataFrame:
    d = raw("pbp", season, PBP).filter(c("season_type") == "REG")
    num = [
        "yards_gained",
        "down",
        "ydstogo",
        "yardline_100",
        "shotgun",
        "two_point_attempt",
        "aborted_play",
        "qb_kneel",
        "qb_spike",
        "qb_scramble",
        "qb_dropback",
        "epa",
        "air_yards",
    ]
    return d.with_columns(
        c(num).cast(pl.Float64),
        c("play_id").cast(pl.Int64),
        c("season").cast(pl.Int32),
        c("week").cast(pl.Int32),
        franchise("posteam"),
        franchise("defteam"),
    )


def clean_runs(p: pl.DataFrame) -> pl.DataFrame:
    """Designed runs and their cells: no kneels, spikes, two-point tries, fumbled snaps or scrambles."""
    r = p.filter(
        (c("play_type") == "run") & c("rusher_player_id").is_not_null() & c("down").is_not_null() & c("yards_gained").is_not_null()
        & (c("two_point_attempt").fill_null(0) == 0) & (c("aborted_play").fill_null(0) == 0)
        & (c("qb_kneel").fill_null(0) == 0) & (c("qb_scramble").fill_null(0) == 0)
    )  # fmt: skip
    return r.with_columns(
        togo=c("ydstogo")
        .cut([1, 2, 4, 7, 9, 10], labels=[str(i) for i in range(7)])
        .cast(pl.String),
        field=c("yardline_100")
        .cut([2, 5, 10, 20, 50, 80, 95], labels=[str(i) for i in range(8)])
        .cast(pl.String),
        gun=c("shotgun").fill_null(0),
        stuff=(c("yards_gained") <= 0).cast(pl.Float64),
        big=(c("yards_gained") >= 8).cast(pl.Float64),
        y20=c("yards_gained").clip(upper_bound=20.0),
    )


@cache
def runs(first: int = 2006) -> pl.DataFrame:
    """Backs' and everyone's designed runs, 2006 on, with the carrier's position."""
    out = []
    for s in range(first, LAST + 1):
        pos = rosters(s).select(rusher_player_id="gsis_id", pos="position")
        out.append(clean_runs(pbp(s)).join(pos, on="rusher_player_id", how="left"))
    return pl.concat(out).with_columns(back=c("pos").is_in(BACKS).fill_null(False))


@cache
def participation(season: int) -> pl.DataFrame:
    p = raw(
        "participation",
        season,
        ["nflverse_game_id", "play_id", "offense_players", "defenders_in_box", "offense_personnel"],
    )
    return p.select(
        game_id="nflverse_game_id",
        play_id=c("play_id").cast(pl.Int64),
        on="offense_players",
        box=c("defenders_in_box").cast(pl.Float64),
        group=personnel.offense_group(c("offense_personnel")),
    )


def with_participation(r: pl.DataFrame) -> pl.DataFrame:
    part = pl.concat([participation(s) for s in range(2016, LAST + 1)])
    j = r.filter(c("season") >= 2016).join(part, on=["game_id", "play_id"], how="inner")
    return j.with_columns(boxb=c("box").clip(5, 9).cast(pl.Int32))


SITUATION = [
    ["down"],
    ["down", "togo"],
    ["down", "togo", "field"],
    ["down", "togo", "field", "gun"],
]


def expected(rows: pl.DataFrame, value: str, seasons, box: bool = False) -> pl.DataFrame:
    """Rows of `seasons` with `oe` = value minus what earlier seasons expect in the same situation."""
    levels = SITUATION + ([["down", "togo", "field", "gun", "boxb"]] if box else [])
    got = A.expected_from_earlier(rows, value, levels, list(seasons))
    return got.with_columns(oe=c(value) - c("expected"))


def codes(df: pl.DataFrame, *cols: str) -> np.ndarray:
    """Integer codes for the combination of `cols`."""
    return df.select(pl.struct(cols).rank("dense")).to_series().to_numpy().astype(np.int64) - 1


def cluster_slope(rx: np.ndarray, y: np.ndarray, cluster: np.ndarray) -> tuple[float, float]:
    """Slope of y on an already residualized x and its cluster-robust standard error."""
    sxx = rx @ rx
    b = rx @ y / sxx
    e = y - b * rx
    s = np.bincount(cluster, weights=rx * e)
    g = len(s)
    return float(b), float(np.sqrt(g / (g - 1) * (s**2).sum()) / sxx)


def interval(b: float, se: float) -> str:
    return f"{b:+.4f} (90% {b - 1.645 * se:+.4f} to {b + 1.645 * se:+.4f})"


def shuffle_within(values: np.ndarray, group: np.ndarray, rg: np.random.Generator) -> np.ndarray:
    order = np.lexsort((rg.random(len(values)), group))
    base = np.argsort(group, kind="stable")
    out = values.copy()
    out[base] = values[order]
    return out


def boot_mean(
    cluster_sum: np.ndarray, cluster_n: np.ndarray, draws: int = 2000, seed: int = SEED
) -> tuple[float, float]:
    rg = np.random.default_rng(seed)
    i = rg.integers(0, len(cluster_sum), (draws, len(cluster_sum)))
    m = cluster_sum[i].sum(1) / cluster_n[i].sum(1)
    lo, hi = np.quantile(m, [0.05, 0.95])
    return float(lo), float(hi)


def say(*a) -> None:
    print(*a, flush=True)


def names() -> dict:
    return dict(
        pl.concat([rosters(s) for s in range(2016, LAST + 1)])
        .unique("gsis_id", keep="last")
        .select("gsis_id", "full_name")
        .iter_rows()
    )


if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
