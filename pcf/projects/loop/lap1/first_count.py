"""How many prop lines can be scored, 2022-2025, and how small an edge they can show. Reads no 2026 outcome (the props vault)."""
import sys
import numpy as np, pandas as pd
D = sys.argv[1]
p = pd.read_parquet(f"{D}/interim/espn_odds/props.parquet")
p = p[(p.season <= 2025) & (p.seasontype == 2)].dropna(subset=["current_line", "gsis_id"])
M = {"Total Passing Yards": "passing_yards", "Total Rushing Yards": "rushing_yards", "Total Receiving Yards": "receiving_yards", "Total Receptions": "receptions"}
p["mk"] = p.market_name.str.replace(r"\s*\(incl.*\)", "", regex=True).str.strip()
print(p[p.season == 2024].mk.value_counts().head(25).to_string())
p = p[p.mk.isin(M)].copy(); p["stat"] = p.mk.map(M)
import nflreadpy as nfl
s = nfl.load_player_stats([2022, 2023, 2024, 2025]).to_pandas()
s = s[s.season_type == "REG"][["player_id", "season", "week", "passing_yards", "rushing_yards", "receiving_yards", "receptions"]].melt(["player_id", "season", "week"], var_name="stat", value_name="y")
k = ["season", "week", "gsis_id", "stat"]
# The main line is listed twice (over and under); alternate lines once. Median of everything gave overs winning 32-45%.
d = p.groupby(k + ["open_line", "current_line"], dropna=False).size().rename("r").reset_index()
pl = p[k].drop_duplicates().groupby("season").size()
d = d[d.r == 2]; c = d.groupby(k).current_line.transform("size")
print("player-lines", pl.to_dict(), "| exactly one doubled line", d[c == 1].groupby("season").size().to_dict(), "| more than one", (d[c > 1][k].drop_duplicates().groupby("season").size()).to_dict())
p = d[c == 1]
g = p.groupby(k).agg(open=("open_line", "median"), close=("current_line", "median"), n=("current_line", "size"), nu=("current_line", "nunique")).reset_index()
j = g.merge(s, left_on=["season", "week", "gsis_id", "stat"], right_on=["season", "week", "player_id", "stat"])
j["over"] = (j.y > j.close) + 0.5 * (j.y == j.close)
j["moved"] = (j.open != j.close) & j.open.notna()
j["ae_o"] = (j.y - j.open).abs(); j["ae_c"] = (j.y - j.close).abs()
t = j.groupby(["stat", "season"]).agg(lines=("y", "size"), weeks=("week", "nunique"), several=("nu", lambda x: (x > 1).mean()), has_open=("open", lambda x: x.notna().mean()), moved=("moved", "mean"), mean_move=("open", lambda x: (x - j.loc[x.index, "close"]).abs().mean()), over=("over", "mean"), err_open=("ae_o", "mean"), err_close=("ae_c", "mean"))
print(t.round(3).to_string())
a = j.groupby("season").agg(lines=("y", "size"), over=("over", "mean")); print(a.round(4).to_string())
w = j.groupby(["season", "week"]).over.agg(["mean", "size"]); print("sd of a week's over rate", w.groupby("season")["mean"].std().round(3).to_dict())
for f in (1, .25, .1):
    print(f"betting {f:.0%} of lines:", {int(k): f"{int(v*f)} bets, 90% +/-{1.645*50/np.sqrt(v*f):.1f} pts of win rate" for k, v in a.lines.items()})
