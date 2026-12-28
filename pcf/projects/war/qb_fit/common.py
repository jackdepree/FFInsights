# ruff: noqa: E501
"""Quarterback fit (H398, H396, H397, I1545): shared loading. Rules: RULES.md (committed first).
Run from pcf/ with PYTHONPATH=src and PCF_DATA_DIR at the main checkout's data (reads only)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "retro" / "batches"))
from n29_common import FRANCHISE, coaches  # noqa: E402,F401  (seals seasons past 2024)

from pcf.config import get_config  # noqa: E402

c = pl.col
SEED = 20261228
FIRST, LAST = 2016, 2024
COPIES = 19

PBP = [
    "game_id", "play_id", "season", "week", "season_type", "posteam", "home_team", "home_coach", "away_coach",
    "passer_id", "passer_player_id", "rusher_player_id", "play_type", "qb_dropback", "qb_scramble",
    "qb_kneel", "qb_spike", "two_point_attempt", "aborted_play", "sack", "pass_attempt", "air_yards",
    "complete_pass", "pass_location", "down", "ydstogo", "yardline_100", "score_differential",
    "half_seconds_remaining", "run_location", "run_gap", "epa",
]  # fmt: skip


class Out:
    def __init__(self, name: str):
        self.name, self.lines = name, []

    def __call__(self, *parts):
        line = " ".join(str(p) for p in parts)
        self.lines.append(line)
        print(line, flush=True)

    def save(self):
        (HERE / f"{self.name}.txt").write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def data_dir() -> Path:
    return get_config().zone("outputs").parent


def qb_seasons() -> pl.DataFrame:
    """(gsis_id, season) whose most common roster position that season is QB."""
    d = data_dir() / "tables" / "player_game" / "roster"
    f = pl.concat(
        [
            pl.read_parquet(
                d / f"season={s}" / "data.parquet", columns=["gsis_id", "season", "position"]
            )
            for s in range(FIRST, LAST + 1)
        ]
    )
    f = f.group_by("gsis_id", "season", "position").len()
    f = f.sort(["gsis_id", "season", "len", "position"], descending=[False, False, True, False])
    f = f.group_by("gsis_id", "season", maintain_order=True).first()
    return f.filter(c("position") == "QB").select("gsis_id", "season")


def plays() -> pl.DataFrame:
    """Regular-season runs and passes (no kneels, spikes, two-point tries, aborted snaps), with
    time to throw and pressure, the passer, and flags for designed QB runs and sneaks."""
    frames = []
    for s in range(FIRST, LAST + 1):
        p = pl.read_parquet(
            data_dir() / "raw" / "nflverse" / "pbp" / f"season={s}" / f"play_by_play_{s}.parquet",
            columns=PBP,
        ).with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32))
        t = pl.read_parquet(
            data_dir() / "tables" / "play" / "participation" / f"season={s}" / "data.parquet",
            columns=["game_id", "play_id", "time_to_throw", "was_pressure"],
        ).with_columns(c("play_id").cast(pl.Int64))
        frames.append(p.join(t, on=["game_id", "play_id"], how="left"))
    d = pl.concat(frames, how="vertical_relaxed")
    d = d.filter(
        (c("season_type") == "REG")
        & c("play_type").is_in(["run", "pass"])
        & (c("qb_kneel").fill_null(0) == 0)
        & (c("qb_spike").fill_null(0) == 0)
        & (c("two_point_attempt").fill_null(0) == 0)
        & (c("aborted_play").fill_null(0) == 0)
        & c("posteam").is_not_null()
    )
    d = d.with_columns(
        c("posteam").replace(FRANCHISE),
        passer=pl.coalesce("passer_id", "passer_player_id"),
    )
    q = qb_seasons().with_columns(c("season").cast(pl.Int32), is_qb=pl.lit(True))
    d = d.join(
        q.rename({"gsis_id": "rusher_player_id"}), on=["rusher_player_id", "season"], how="left"
    )
    d = d.with_columns(
        designed=(
            (c("play_type") == "run")
            & c("is_qb").fill_null(False)
            & (c("qb_scramble").fill_null(0) == 0)
            & (c("qb_dropback").fill_null(0) == 0)
        ),
    )
    return d.with_columns(
        sneak=c("designed")
        & (c("ydstogo") <= 1)
        & ((c("run_location") == "middle") | (c("run_gap") == "guard")).fill_null(False)
    )


def main_qb(d: pl.DataFrame) -> pl.DataFrame:
    """team, season: the passer with most dropbacks."""
    x = d.filter((c("qb_dropback") == 1) & c("passer").is_not_null())
    x = x.group_by("posteam", "season", "passer").len()
    x = x.sort(["posteam", "season", "len", "passer"], descending=[False, False, True, False])
    return x.group_by("posteam", "season", maintain_order=True).agg(qb=c("passer").first())


def corr(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 4 or x.std() == 0 or y.std() == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def cluster_draws(cluster, draws: int, rng: np.random.Generator) -> list[np.ndarray]:
    """Row indices for each resample of whole clusters."""
    u, inv = np.unique(np.asarray(cluster), return_inverse=True)
    order = np.argsort(inv, kind="stable")
    rows = np.split(order, np.cumsum(np.bincount(inv))[:-1])
    return [
        np.concatenate([rows[i] for i in rng.integers(0, len(u), len(u))]) for _ in range(draws)
    ]


def oof_logit(x: np.ndarray, y: np.ndarray, groups: np.ndarray, rng, folds: int = 5) -> np.ndarray:
    """Logistic expected value of each row from a fit on the other games."""
    from sklearn.linear_model import LogisticRegression

    games, inv = np.unique(groups, return_inverse=True)
    fold = (rng.permutation(len(games)) % folds)[inv]
    z = (x - x.mean(0)) / np.where(x.std(0) > 0, x.std(0), 1.0)
    out = np.empty(len(y))
    for f in range(folds):
        m = LogisticRegression(C=1e4, max_iter=2000).fit(z[fold != f], y[fold != f])
        out[fold == f] = m.predict_proba(z[fold == f])[:, 1]
    return out


def throws(d: pl.DataFrame) -> pl.DataFrame:
    """Throws with a passer, air yards and a time to throw; `long` is the season's slowest 30% or so."""
    t = d.filter(
        (c("pass_attempt") == 1)
        & (c("sack").fill_null(0) == 0)
        & c("passer").is_not_null()
        & c("air_yards").is_not_null()
        & c("time_to_throw").is_not_null()
    )
    t = t.with_columns(long=c("time_to_throw") >= c("time_to_throw").quantile(0.7).over("season"))
    return t.sort("season", "game_id", "play_id")


def situation(f: pl.DataFrame) -> np.ndarray:
    """Down, log yards to go, yards from the goal, pressure, score margin, seconds left in the half."""
    return (
        f.select(
            (c("down") == 2).fill_null(False).alias("d2"),
            (c("down") == 3).fill_null(False).alias("d3"),
            (c("down") == 4).fill_null(False).alias("d4"),
            c("ydstogo").fill_null(10).log1p(),
            c("yardline_100").fill_null(50),
            c("was_pressure").fill_null(False),
            c("score_differential").fill_null(0),
            c("half_seconds_remaining").fill_null(900),
        )
        .to_numpy()
        .astype(float)
    )


def with_expected(f: pl.DataFrame, outcome: np.ndarray, name: str, rng, extra=()) -> pl.DataFrame:
    """Adds `name` = outcome minus its out-of-fold expectation, fitted inside each season."""
    res = np.empty(f.height)
    season = f["season"].to_numpy()
    for s in np.unique(season):
        i = np.flatnonzero(season == s)
        g = f[i]
        x = situation(g)
        if extra:
            x = np.column_stack([x, g.select(extra).to_numpy().astype(float)])
        res[i] = outcome[i] - oof_logit(x, outcome[i], g["game_id"].to_numpy(), rng)
    return f.with_columns(pl.Series(name, res))


def long_throws(t: pl.DataFrame, rng) -> pl.DataFrame:
    """The long-held throws, with short and deep over expected (`short_oe`, `deep_oe`)."""
    f = t.filter(c("long"))
    f = with_expected(f, (f["air_yards"] < 5).to_numpy().astype(float), "short_oe", rng)
    return with_expected(f, (f["air_yards"] >= 15).to_numpy().astype(float), "deep_oe", rng)
