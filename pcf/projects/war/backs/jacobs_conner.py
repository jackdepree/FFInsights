"""The CEO's Jacobs and Conner table against free counts, 2021-2024. A look, not a test."""

import os

import polars as pl

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse/"
c = pl.col
Y = range(2021, 2025)
COLS = ["season", "week", "season_type", "play_type", "qb_scramble", "posteam", "rusher_player_id", "receiver_player_id", "complete_pass", "rushing_yards", "epa", "game_id"]
p = pl.concat([pl.read_parquet(f"{D}pbp/season={y}", columns=COLS) for y in Y], how="diagonal_relaxed").filter(c("season_type") == "REG")
ro = pl.concat([pl.read_parquet(f"{D}rosters/season={y}", columns=["gsis_id", "full_name", "position"]) for y in Y]).filter(c("position") == "RB").unique("gsis_id")
r = p.filter((c("play_type") == "run") & (c("qb_scramble").fill_null(0) != 1)).join(ro, left_on="rusher_player_id", right_on="gsis_id")
k = p.filter(c("complete_pass") == 1).join(ro, left_on="receiver_player_id", right_on="gsis_id")
long15 = 100 * (c("rushing_yards") >= 15).mean()
a = r.group_by("full_name").agg(runs=pl.len(), long15=long15).filter(c("runs") >= 400).with_columns(rank=c("long15").rank("min", descending=True))
print("runs of 15+, of", a.height, a.filter(c("full_name").is_in(["Josh Jacobs", "James Conner"])).rows())
for n in ("Josh Jacobs", "James Conner"):
    x, y = r.filter(c("full_name") == n), k.filter(c("full_name") == n)
    g = pl.concat([x.select("game_id"), y.select("game_id")]).unique().height
    print(n, "carries", len(x), "catches", len(y), "touches", len(x) + len(y), "games", g)
    print(x.group_by("season", "posteam").agg(runs=pl.len(), ypc=c("rushing_yards").mean().round(2), epa=c("epa").mean().round(3), long15=long15.round(1)).sort("season").rows())
    w = x.with_columns(i=pl.int_range(pl.len()).over("game_id") + 1).group_by(late=c("i") > 15).agg(n=pl.len(), ypc=c("rushing_yards").mean().round(2), epa=c("epa").mean().round(3), long15=long15.round(1)).sort("late")
    print("  runs 1-15 and 16+ in a game:", w.rows())
f = pl.read_parquet(D + "pfr_season_rush").filter(c("season").is_in(list(Y)) & (c("att") > 0)).with_columns(player=c("player").str.replace_all(r"[*+]", ""))
lg = f.filter(c("pos") == "RB").group_by("season").agg(lg=(c("ybc").sum() / c("att").sum()))
print("yards before contact against the average back:")
print(f.filter(c("player").is_in(["Josh Jacobs", "James Conner"])).join(lg, on="season").select("player", "season", "tm", "att", (c("ybc") / c("att")).round(2).alias("before"), c("lg").round(2), (c("yac") / c("att")).round(2).alias("after"), "brk_tkl").sort("player", "season").rows())
# teammates: the same line, other backs
m = f.filter(c("pos") == "RB").join(f.filter(c("player").is_in(["Josh Jacobs", "James Conner"])).select("season", "tm", star="player"), on=["season", "tm"]).filter(c("player") != c("star"))
print("teammates' yards before contact:", m.group_by("star").agg(att=c("att").sum(), before=(c("ybc").sum() / c("att").sum()).round(2)).rows())
