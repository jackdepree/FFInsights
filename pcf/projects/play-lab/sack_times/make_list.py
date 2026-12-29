"""Ten random games of 2023-2024 and every sack in them, for the CEO to time by eye. Whole games keep
the sacks from being picked (highlights show the long and the violent ones). Needs PCF_DATA_DIR."""

import csv
import glob
import os

import pandas as pd

COLS = ["season", "season_type", "week", "game_id", "play_id", "posteam", "defteam", "qtr", "time",
        "down", "ydstogo", "sack", "passer_player_name", "yards_gained"]
root = os.environ["PCF_DATA_DIR"]
files = [f for y in (2023, 2024) for f in glob.glob(f"{root}/raw/nflverse/pbp/season={y}/**/*.parquet", recursive=True)]
d = pd.concat([pd.read_parquet(f, columns=COLS) for f in files]).drop_duplicates(["game_id", "play_id"])
s = d[(d.sack == 1) & (d.season_type == "REG")]
games = pd.Series(sorted(d[d.season_type == "REG"].game_id.unique())).sample(10, random_state=20261229).tolist()
rows, md, i = [], [], 0
for n, g in enumerate(games, 1):
    x = s[s.game_id == g].sort_values("play_id")
    yr, wk, away, home = g.split("_")
    md += [f"### Game {n}: {away} at {home}, week {int(wk)}, {yr} ({len(x)} sacks)", "",
           "| # | Quarter | Clock | Down | Quarterback sacked |", "|---|---|---|---|---|"]
    for r in x.itertuples():
        i += 1
        q = "OT" if r.qtr > 4 else int(r.qtr)
        md.append(f"| {i} | {q} | {r.time} | {int(r.down) if r.down == r.down else '-'} and {int(r.ydstogo)} | {r.passer_player_name} ({r.posteam}) |")
        rows.append([i, g, int(r.play_id), q, r.time, r.posteam, r.defteam, r.passer_player_name])
    md.append("")
with open("list.csv", "w", newline="", encoding="utf8") as f:
    csv.writer(f).writerows([["n", "game_id", "play_id", "quarter", "clock", "offense", "defense", "qb"], *rows])
head = ["# Sacks to time: ten random games", "", "Every sack in ten games drawn at random from 2023 and 2024. "
        "Go in order and stop whenever you like. Any other sack is welcome too; the note-taker marks it as not from the list.", ""]
with open("LIST.md", "w", newline="\r\n", encoding="utf8") as f:
    f.write("\n".join(head + md))
print(i, "sacks", games)
