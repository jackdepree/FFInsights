"""Attach the CEO's 60 Ravens 2023 sack times to plays, by game and order (no clocks were given).

python match_ravens.py <sack_times.csv from the note-taker's branch>   (PCF_DATA_DIR set)
"""

import glob
import os
import sys

import pandas as pd

GAMES = "HOU5 CIN1 IND5 CLE4 PIT3 TEN6 DET5 ARI2 SEA4 CLE4 CIN5 LAC3 LA2 JAX1 SF4 MIA3 PIT3".split()
RAW = os.environ["PCF_DATA_DIR"] + "/raw/nflverse/"


def read(table, cols):
    return pd.concat(
        pd.read_parquet(f, columns=cols) for f in glob.glob(f"{RAW}{table}/season=2023/*.parquet")
    )


said = pd.read_csv(sys.argv[1], dtype=str)
col = next(c for c in said.columns if said[c].iloc[116:].eq("hands").all())
secs = said[said.columns[said.columns.get_loc(col) - 1]].iloc[116:].astype(float).tolist()
cols = ["game_id", "play_id", "week", "season_type", "qtr", "time", "posteam", "defteam", "sack"]
d = read("pbp", cols + ["passer_player_name"])
d = d[(d["sack"] == 1) & (d.defteam == "BAL") & (d.season_type == "REG")]
d = d.sort_values(["week", "play_id"])
real = [f"{t}{n}" for (_, t), n in d.groupby(["week", "posteam"], sort=False).size().items()]
assert real == GAMES and len(d) == len(secs) == 60
d.insert(0, "row", range(117, 177))
d["seconds"], d["stop_rule"], d["note"] = secs, "hands", "matched by game and order"
out = ["row", "game_id", "play_id", "seconds", "stop_rule", "qtr", "time", "posteam", "defteam"]
d[out + ["passer_player_name", "note"]].to_csv("matched_ravens_2023_SEALED.csv", index=False)
p = read("participation", ["nflverse_game_id", "play_id", "time_to_throw"])
x = d.merge(p, left_on=["game_id", "play_id"], right_on=["nflverse_game_id", "play_id"])
x = x[x.time_to_throw.notna()]
print("matched", len(d), "| charted too:", len(x), "| CEO minus charted:", (x.seconds - x.time_to_throw).round(2).tolist())
