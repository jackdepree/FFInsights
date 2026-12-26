# ruff: noqa: E501
"""N29: week-to-week and season-to-season consistency of the batch's new per-game measures
(`pcf.validation.consistency`, for CONSISTENCY.md). Writes n29_consistency.txt."""

from __future__ import annotations

from n29_common import LAST, Out, c, pbp, pl, seasons_table, throws  # fmt: skip
from n29_measures import short_catches, target_rows

from pcf.validation.consistency import consistency

out = Out("n29_consistency")


def report(label: str, plays: pl.DataFrame, unit: str, value: str, min_n: int) -> None:
    """Per unit-game means, for unit-seasons with `min_n` or more plays."""
    keep_ = plays.group_by(unit, "season").len().filter(c("len") >= min_n).drop("len")
    g = (
        plays.join(keep_, on=[unit, "season"])
        .group_by(unit, "season", "week")
        .agg(c(value).mean())
        .sort(unit, "season", "week")
    )
    r = consistency(g, [value], unit=unit).row(0, named=True)
    out(f"{label}: week r {r['week_r']:+.2f} ({r['week_lo']:+.2f} to {r['week_hi']:+.2f}, {r['unit_seasons']} unit-seasons); "
        f"season r {r['season_r']:+.2f} ({r['season_lo']:+.2f} to {r['season_hi']:+.2f}, {r['season_pairs']} pairs): {r['verdict']}")  # fmt: skip


d = pbp(2016)
t = throws(d).filter(c("passer").is_not_null() & c("air_yards").is_not_null())
part = seasons_table(
    "play", "participation", range(2016, LAST + 1), ["game_id", "play_id", "number_of_pass_rushers"]
).with_columns(c("play_id").cast(pl.Int64))
blitz = t.join(part, on=["game_id", "play_id"]).filter(c("number_of_pass_rushers") >= 5)
blitz = blitz.with_columns(deep=(c("air_yards") >= 15).cast(pl.Float64)).with_columns(
    deep=c("deep") - c("deep").mean().over("season")
)
report("deep share against the blitz, QB (less the season's share)", blitz, "passer", "deep", 60)
report("deep share against the blitz, offense", blitz, "posteam", "deep", 60)
report(
    "yards after the catch over expected, short completions, receiver",
    short_catches(),
    "receiver_player_id",
    "yac_oe",
    25,
)
report(
    "designed share of targets, receiver (2022-24)",
    target_rows(),
    "receiver_player_id",
    "designed",
    40,
)
ftn = seasons_table(
    "play",
    "ftn",
    range(2022, LAST + 1),
    ["game_id", "play_id", "is_catchable_ball", "is_contested_ball", "is_drop"],
).with_columns(c("play_id").cast(pl.Int64))
balls = (
    throws(pbp(2022))
    .filter(c("receiver_player_id").is_not_null())
    .join(ftn, on=["game_id", "play_id"])
    .filter(c("is_catchable_ball") & ~c("is_contested_ball"))
)
balls = balls.with_columns(drop=c("is_drop").cast(pl.Float64))
report(
    "drops per catchable uncontested ball, receiver (2022-24)",
    balls,
    "receiver_player_id",
    "drop",
    30,
)
report(
    "drops per catchable uncontested ball, QB (2022-24)",
    balls.filter(c("passer").is_not_null()),
    "passer",
    "drop",
    150,
)
out.save()
