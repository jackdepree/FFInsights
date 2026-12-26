"""Per player-game counts, 2006-2024 regular season: grid_model's tables.py, plus the four extra
counts the CEO's links need. Writes _cache/players.parquet. Nothing is measured here.

Needs PYTHONPATH=pcf/src and PCF_DATA_DIR."""
from __future__ import annotations

from pathlib import Path

import polars as pl

import link_spec  # noqa: F401  (puts grid_model on the path)
import tables  # grid_model's, read only

c = pl.col
HERE = Path(__file__).resolve().parent
CACHE = HERE / "_cache"
KEYS = tables.KEYS

TACKLES = [f"{k}_{i}_player_id" for k, n in (("solo_tackle", 2), ("assist_tackle", 4),
                                             ("tackle_with_assist", 2)) for i in range(1, n + 1)]
SACKS = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id"]
TFL = ["tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]


def melt(p: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    """One row per (game, play, player) credited in any of `cols`, scrimmage plays."""
    q = p.filter(c("scrim"))
    return pl.concat([q.select("game_id", "play_id", c(x).alias("gsis_id")) for x in cols]) \
             .filter(c("gsis_id").is_not_null()).unique()


def ceo_counts(p: pl.DataFrame) -> list[pl.DataFrame]:
    """tkl_other (tackles on plays with no sack or tackle-for-loss credit for him), bigplay (sacks,
    halves as 0.5, plus tackles for loss on other plays) and def_db (dropbacks he was on for)."""
    on = ["game_id", "play_id", "gsis_id"]
    big = pl.concat([melt(p, SACKS), melt(p, TFL)]).unique()
    other = melt(p, TACKLES).join(big, on=on, how="anti") \
        .group_by(KEYS).agg(tkl_other=pl.len().cast(pl.Float64))
    q = p.filter(c("scrim"))
    sacks = pl.concat(
        [q.select("game_id", "play_id", c(x).alias("gsis_id"),
                  v=pl.lit(1.0 if x == "sack_player_id" else 0.5)) for x in SACKS]) \
        .filter(c("gsis_id").is_not_null())
    loss = melt(p, TFL).join(melt(p, SACKS), on=on, how="anti") \
        .select(*on, v=pl.lit(1.0))
    bigplay = pl.concat([sacks, loss]).group_by(KEYS).agg(bigplay=c("v").sum())

    field = tables.load("player_play/on_field", ["game_id", "play_id", "side", "gsis_id"])
    field = field.filter(c("side") == "defense").with_columns(c("play_id").cast(pl.Int64))
    assert field.height > 0
    ddb = field.join(p.filter(c("scrim") & c("db")).select("game_id", "play_id"),
                     on=["game_id", "play_id"]) \
        .group_by(KEYS).agg(def_db=pl.len().cast(pl.Float64))
    return [other, bigplay, ddb]


def main() -> None:
    CACHE.mkdir(exist_ok=True)
    p = tables.plays()
    players = tables.build_players(p)
    for x in ceo_counts(p):
        players = players.join(x, on=KEYS, how="left")
    players = players.with_columns(
        [c(k).fill_null(0.0) for k in ("tkl_other", "bigplay")]
    ).with_columns(def_db=pl.when(c("season") >= 2016).then(c("def_db").fill_null(0.0)))
    assert players["season"].max() <= 2024
    players.write_parquet(CACHE / "players.parquet")
    print("players", players.shape, "seasons", players["season"].min(), players["season"].max())


if __name__ == "__main__":
    main()
