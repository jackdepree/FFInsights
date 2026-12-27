"""The CEO's film traits for three backs against free counts, 2021-2024. A look, not a test."""

import os

import polars as pl

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse/"
c = pl.col
Y = range(2021, 2025)
pbp = pl.concat([pl.read_parquet(f"{D}pbp/season={y}", columns=["season_type", "play_type", "qb_scramble", "rusher_player_id", "rushing_yards", "epa"]) for y in Y])
ro = pl.concat([pl.read_parquet(f"{D}rosters/season={y}", columns=["gsis_id", "full_name", "position"]) for y in Y]).filter(c("position") == "RB").unique("gsis_id")
r = pbp.filter((c("season_type") == "REG") & (c("play_type") == "run") & (c("qb_scramble").fill_null(0) != 1)).join(ro, left_on="rusher_player_id", right_on="gsis_id")
a = r.group_by("full_name").agg(runs=pl.len(), long20=100 * (c("rushing_yards") >= 20).mean(), four=100 * (c("rushing_yards") >= 4).mean(), epa=c("epa").mean())
f = pl.read_parquet(D + "pfr_season_rush").filter(c("season").is_in(list(Y))).unique(["season", "pfr_id", "tm"])
print("rows per man-season above one:", f.group_by("season", "pfr_id").len().filter(c("len") > 1).height)
f = f.group_by(full_name=c("player").str.replace_all(r"[*+]", "")).agg(att=c("att").sum(), before=c("ybc").sum() / c("att").sum(), after=c("yac").sum() / c("att").sum(), broken=100 * c("brk_tkl").sum() / c("att").sum())
t = a.join(f, on="full_name").filter(c("runs") >= 400)
for k in ("long20", "four", "epa", "before", "after", "broken"):
    t = t.with_columns(c(k).rank("min", descending=True).cast(int).alias("r_" + k))
print("backs with 400+ runs:", t.height)
for n in ("Saquon Barkley", "Josh Jacobs", "James Conner", "Derrick Henry", "Alvin Kamara", "Austin Ekeler"):
    x = t.filter(c("full_name") == n)
    if x.height:
        x = x.row(0, named=True)
        print(n, x["runs"], x["att"], *(f"{k} {x[k]:.2f} (#{x['r_' + k]})" for k in ("long20", "four", "epa", "before", "after", "broken")), sep=" | ")
