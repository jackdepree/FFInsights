"""Real gains on runs of 5+ yards, 2021-2024, for the version 2.0 handover. Writes real_gains.csv.

Run: PCF_DATA_DIR=<pcf/data> python make_gains.py. The filter is REAL_RUNS.md's: runs by non-quarterbacks with
40 or more yards of field ahead and 5 to 9 in the box; no kneels, scrambles or two-point tries. 2025 is never read.
"""

from __future__ import annotations

import os
from collections import Counter
from pathlib import Path

import polars as pl

SEASONS = (2021, 2022, 2023, 2024)
OUT = Path(__file__).with_name("real_gains.csv")


def read(raw: Path, table: str, season: int, columns: list[str]) -> pl.DataFrame:
    return pl.concat([pl.read_parquet(f, columns=columns) for f in (raw / table / f"season={season}").glob("*.parquet")])


def runs(season: int) -> pl.DataFrame:
    raw = Path(os.environ["PCF_DATA_DIR"]) / "raw" / "nflverse"
    pbp = read(raw, "pbp", season, ["game_id", "play_id", "rush_attempt", "qb_kneel", "qb_scramble",
                                    "two_point_attempt", "yardline_100", "rusher_player_id", "rushing_yards"])
    qbs = read(raw, "weekly_rosters", season, ["gsis_id", "position"]).filter(pl.col("position") == "QB")["gsis_id"]
    part = read(raw, "participation", season, ["nflverse_game_id", "play_id", "defenders_in_box"])
    pbp = pbp.filter(
        (pl.col("rush_attempt") == 1) & (pl.col("qb_kneel") == 0) & (pl.col("qb_scramble") == 0)
        & (pl.col("two_point_attempt") == 0) & (pl.col("yardline_100") >= 40)
        & pl.col("rushing_yards").is_not_null() & ~pl.col("rusher_player_id").is_in(qbs.drop_nulls().unique().implode())
    )
    return pbp.with_columns(pl.col("play_id").cast(pl.Int64)).join(
        part.rename({"nflverse_game_id": "game_id"}).with_columns(pl.col("play_id").cast(pl.Int64)),
        on=["game_id", "play_id"], how="inner", validate="1:1",
    ).filter(pl.col("defenders_in_box").is_between(5, 9))


def main() -> None:
    all_runs = pl.concat([runs(s) for s in SEASONS])
    gains = all_runs["rushing_yards"].cast(pl.Int64).to_list()
    n = len(gains)
    print(f"runs {n} (REAL_RUNS.md: 32,937); mean {sum(gains) / n:.2f} (4.69); 0 or less {sum(g <= 0 for g in gains) / n:.1%} "
          f"(16.1%); 5+ {sum(g >= 5 for g in gains) / n:.1%} (37%); 10+ {sum(g >= 10 for g in gains) / n:.1%} (11.5%); "
          f"30+ {sum(g >= 30 for g in gains) / n:.2%} (1.2%)")
    counts = Counter(g for g in gains if g >= 5)
    OUT.write_text("gain,runs\n" + "".join(f"{g},{counts[g]}\n" for g in sorted(counts)), encoding="utf-8", newline="\n")
    print(f"{OUT.name}: {sum(counts.values())} runs of 5+, {len(counts)} gains, longest {max(counts)}")


if __name__ == "__main__":
    main()
