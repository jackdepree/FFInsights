# ruff: noqa: E501, E402, I001, C408, B023, SIM115
"""Facts behind the CEO's document on WAR's blind spots, 2021-2024 regular seasons. Counts, not tests."""

import os

import polars as pl

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse/"
c = pl.col
K = [
    "game_id",
    "season_type",
    "play_type",
    "posteam",
    "down",
    "ydstogo",
    "yards_gained",
    "yardline_100",
    "epa",
    "wp",
    "wind",
    "roof",
    "qtr",
    "score_differential",
    "fixed_drive",
    "drive_start_transition",
    "qb_dropback",
]
p = pl.concat(
    [pl.read_parquet(f"{D}pbp/season={y}", columns=K) for y in range(2021, 2025)],
    how="diagonal_relaxed",
)
p = p.filter(
    (c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null()
)
n = len(p)
print("plays", n)
x = p.filter((c("down") == 1) & (c("ydstogo") == 10) & c("yardline_100").is_between(30, 80))
print(
    "1st and 10, gain of 4, 5, 6: average points",
    {g: round(x.filter(c("yards_gained") == g)["epa"].mean(), 2) for g in (4, 5, 6)},
)
d = p.group_by("game_id", "posteam", "fixed_drive").agg(
    start=c("yardline_100").first(),
    total=c("epa").sum(),
    k=pl.len(),
    how=c("drive_start_transition").first(),
)
for name, f in (
    ("inside the opponent's 10", c("start") <= 10),
    ("inside the opponent's 20", c("start") <= 20),
    ("all others", c("start") > 20),
):
    y = d.filter(f)
    print(
        f"drives starting {name}: {len(y)}, points added a drive {y['total'].mean():+.2f}, a play {y['total'].sum() / y['k'].sum():+.3f}"
    )
print(
    "plays beyond 3.5 points either way:",
    f"{100 * p.filter(c('epa').abs() > 3.5).height / n:.1f}%",
    " beyond 4:",
    f"{100 * p.filter(c('epa').abs() > 4).height / n:.1f}%",
)
g = p.filter((c("wp") < 0.05) | (c("wp") > 0.95))
print("plays with win chance under 5% or over 95%:", f"{100 * len(g) / n:.1f}%")
t = p.filter((c("qtr") == 4) & (c("score_differential") <= -17) & (c("qb_dropback") == 1))
o = p.filter(c("qb_dropback") == 1)
print(
    "dropbacks down 17+ in the 4th:",
    f"{100 * len(t) / len(o):.1f}%, points each {t['epa'].mean():+.3f}; all dropbacks {o['epa'].mean():+.3f}",
)
w = o.filter(c("roof").is_in(["outdoors", "open"]) & c("wind").is_not_null())
for a, b in ((0, 10), (10, 15), (15, 20), (20, 99)):
    y = w.filter((c("wind") >= a) & (c("wind") < b))
    print(
        f"wind {a}-{b}: {len(y)} dropbacks ({100 * len(y) / len(o):.1f}% of all), points each {y['epa'].mean():+.3f}, games {y['game_id'].n_unique()}"
    )
