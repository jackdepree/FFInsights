"""The price of a sack in pressures, from 2023-24 expected points (RULES_LAB2.md)."""

import os, sys
import polars as pl
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import core
c = pl.col
out = []
for s in (2023, 2024):
    p = core.rows("raw/nflverse/pbp", s, ["game_id", "play_id", "season_type", "qb_dropback", "qb_kneel", "qb_spike", "two_point_attempt", "sack", "epa", "week"])
    p = p.filter((c("season_type") == "REG") & (c("qb_dropback") == 1) & (c("qb_kneel") == 0) & (c("qb_spike") == 0) & (c("two_point_attempt").fill_null(0) == 0) & c("epa").is_not_null()).with_columns(c("play_id").cast(pl.Int64))
    q = core.rows("raw/nflverse/participation", s, ["game_id", "play_id", "was_pressure"], {"nflverse_game_id": "game_id"}).with_columns(c("play_id").cast(pl.Int64))
    out.append(p.join(q, on=["game_id", "play_id"], how="left"))
p = pl.concat(out, how="diagonal_relaxed").with_columns(kind=pl.when(c("sack") == 1).then(pl.lit("sack")).when(c("was_pressure").cast(pl.Boolean)).then(pl.lit("pressure, no sack")).when(c("was_pressure").cast(pl.Boolean).not_()).then(pl.lit("clean")))
t = p.drop_nulls("kind").group_by("kind").agg(n=pl.len(), epa=c("epa").mean()).sort("kind")
m = dict(zip(t["kind"], t["epa"]))
print(t)
a, b = m["clean"] - m["pressure, no sack"], m["clean"] - m["sack"]
print(f"a pressure with no sack costs {a:.3f} EPA, a sack {b:.3f}; price of a sack in pressures {b / a:.2f}")
