"""RULES_LAB2.md's anchor: how far a real rusher's sacks per pressure repeat between his odd and
even games of one season (front men with 150+ pass snaps, 2018-2024, PFR pressures)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402

c = pl.col
g = core.games().filter(c("season").is_between(2018, 2024))
sacks = []
for s in range(2018, 2025):
    p = core.rows("raw/nflverse/pbp", s, ["game_id", "week", "season_type", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "two_point_attempt"])
    p = p.filter((c("season_type") == "REG") & (c("two_point_attempt").fill_null(0) == 0))
    for col, w in (("sack_player_id", 1.0), ("half_sack_1_player_id", 0.5), ("half_sack_2_player_id", 0.5)):
        sacks.append(p.select("game_id", gsis_id=c(col), sk=pl.lit(w)).drop_nulls("gsis_id"))
sacks = pl.concat(sacks).group_by("game_id", "gsis_id").agg(sk=c("sk").sum())
g = g.join(sacks, on=["game_id", "gsis_id"], how="left").with_columns(sk=c("sk").fill_null(0.0))
front = core.men_table(g).filter((c("snaps") >= 150) & c("grp").is_not_null()).select("gsis_id", "season", "grp")
half = g.filter(c("pfr").is_not_null()).with_columns(odd=c("week") % 2)
half = half.group_by("gsis_id", "season", "odd").agg(sk=c("sk").sum(), pfr=c("pfr").sum()).filter(c("pfr") > 0)
half = half.with_columns(share=c("sk") / c("pfr"))
x = front.join(half.filter(c("odd") == 1), on=["gsis_id", "season"]).join(half.filter(c("odd") == 0), on=["gsis_id", "season"], suffix="_even")
print("sacks per pressure, odd games against even games, same season")
for grp in ("edge", "interior"):
    d = x.filter(c("grp") == grp)
    r = [np.corrcoef(a["share"], a["share_even"])[0, 1] for _, a in d.group_by("season")]
    print(f"  {grp:8s} r {np.mean(r):+.3f} (7 seasons {min(r):+.3f} to {max(r):+.3f}), {d.height} man-seasons, "
          f"median share {d['share'].median():.3f}, median pressures a half {d['pfr'].median():.0f}")
