"""How far teammate running backs really differ, 2021-2024 (RULES_V2_3.md). Run: PCF_DATA_DIR=<pcf/data> python teammates24.py

Runs as in REAL_RUNS.md (make_gains.py). Backs with 50 or more runs for one team in one season, on teams with two or
more such backs. The true spread is the seen spread between teammates with the luck of a finite number of runs taken
out; 2025 is never read.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import polars as pl

from make_gains import SEASONS, read

MIN_RUNS, DRAWS = 50, 2000


def runs(season: int) -> pl.DataFrame:
    raw = Path(os.environ["PCF_DATA_DIR"]) / "raw" / "nflverse"
    pbp = read(raw, "pbp", season, ["game_id", "play_id", "rush_attempt", "qb_kneel", "qb_scramble", "posteam",
                                    "two_point_attempt", "yardline_100", "rusher_player_id", "rushing_yards"])
    pos = read(raw, "weekly_rosters", season, ["gsis_id", "position"])
    backs = pos.filter(pl.col("position").is_in(["RB", "FB"]))["gsis_id"].drop_nulls().unique()
    part = read(raw, "participation", season, ["nflverse_game_id", "play_id", "defenders_in_box"])
    pbp = pbp.filter(
        (pl.col("rush_attempt") == 1) & (pl.col("qb_kneel") == 0) & (pl.col("qb_scramble") == 0)
        & (pl.col("two_point_attempt") == 0) & (pl.col("yardline_100") >= 40)
        & pl.col("rushing_yards").is_not_null() & pl.col("rusher_player_id").is_in(backs.implode())
    )
    return pbp.with_columns(pl.col("play_id").cast(pl.Int64)).join(
        part.rename({"nflverse_game_id": "game_id"}).with_columns(pl.col("play_id").cast(pl.Int64)),
        on=["game_id", "play_id"], how="inner", validate="1:1",
    ).filter(pl.col("defenders_in_box").is_between(5, 9)).with_columns(season=pl.lit(season))


def teams(all_runs: pl.DataFrame) -> list:
    """One array of the gains of each back, for every team-season with two or more backs."""
    out: dict = {}
    for (season, team, _), g in all_runs.sort("season", "posteam", "rusher_player_id", "game_id", "play_id").group_by(
            ["season", "posteam", "rusher_player_id"], maintain_order=True):
        if g.height >= MIN_RUNS:
            out.setdefault((season, team), []).append(g["rushing_yards"].to_numpy().astype(float))
    return [v for v in out.values() if len(v) >= 2]


def parts(groups: list, of) -> np.ndarray:
    """For each team-season: (backs - 1), seen variance between its backs, and the part luck would give."""
    rows = []
    for backs in groups:
        x = [of(g) for g in backs]
        means = np.array([v.mean() for v in x])
        rows.append((len(x) - 1, means.var(ddof=1), np.mean([v.var(ddof=1) / len(v) for v in x])))
    return np.array(rows)


def spread(rows: np.ndarray) -> float:
    w = rows[:, 0]
    return float(np.sqrt(max(0.0, np.sum(w * (rows[:, 1] - rows[:, 2])) / w.sum())))


def report(name: str, groups: list, of, unit: str, scale: float, planted: float) -> None:
    g = np.random.default_rng(24)
    rows = parts(groups, of)
    boot = [spread(rows[g.integers(len(rows), size=len(rows))]) for _ in range(DRAWS)]
    seen = float(np.sqrt(np.average(rows[:, 1], weights=rows[:, 0])))
    luck = float(np.sqrt(np.average(rows[:, 2], weights=rows[:, 0])))
    # noise check: deal each team-season's runs back to its backs at random, then add a known spread
    null, plant = [], []
    for _ in range(300):
        dealt, seeded = [], []
        for backs in groups:
            pool = g.permutation(np.concatenate([of(b) for b in backs]))
            cut = np.split(pool, np.cumsum([len(b) for b in backs])[:-1])
            dealt.append(cut)
            shift = g.normal(0, planted, len(cut))
            if unit == "points":  # success is 0 or 1: draw it again with the back's own rate
                seeded.append([(g.random(len(c)) < np.clip(pool.mean() + s, 0, 1)).astype(float) for c, s in zip(cut, shift)])
            else:
                seeded.append([c + s for c, s in zip(cut, shift)])
        null.append(spread(parts(dealt, lambda v: v)))
        plant.append(spread(parts(seeded, lambda v: v)))
    q = lambda v, p: scale * float(np.quantile(v, p))  # noqa: E731
    print(f"{name} ({unit}): seen spread {scale * seen:.2f}, luck alone {scale * luck:.2f}, "
          f"true spread {scale * spread(rows):.2f} (90% range {q(boot, .05):.2f} to {q(boot, .95):.2f})")
    print(f"    noise check, runs dealt at random: middle {q(null, .5):.2f}, 95th of 100 {q(null, .95):.2f}; "
          f"planted {scale * planted:.2f}: middle {q(plant, .5):.2f} (90% {q(plant, .05):.2f} to {q(plant, .95):.2f})")


def main() -> None:
    groups = teams(pl.concat([runs(s) for s in SEASONS]))
    backs = sum(len(t) for t in groups)
    n = sum(len(b) for t in groups for b in t)
    print(f"2021-2024: {len(groups)} team-seasons, {backs} back-seasons, {n} runs")
    report("success (4+ yards)", groups, lambda v: (v >= 4).astype(float), "points", 100.0, 0.04)
    report("mean yards, counting no more than 5", groups, lambda v: np.minimum(v, 5.0), "yards", 1.0, 0.25)


if __name__ == "__main__":
    main()
