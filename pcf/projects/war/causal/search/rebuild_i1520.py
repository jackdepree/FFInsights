# ruff: noqa: E501
"""A second route to I1520's "can't see it": how precisely can any split of 2021-2024 into thirds compare a star's gaps?
No forest and no shared code; the split is random, so no answer is opened. Needs PCF_DATA_DIR."""
import glob
import os

import numpy as np
import pandas as pd

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse"
read = lambda kind, y, cols: pd.read_parquet(glob.glob(f"{D}/{kind}/season={y}/*.parquet")[0], columns=cols)  # noqa: E731
CR = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]

rows = []
for y in range(2021, 2025):
    last = read("pbp", y - 1, ["season_type", *CR])
    made = last[last.season_type == "REG"][CR].stack().value_counts()
    ros = read("rosters", y, ["gsis_id", "depth_chart_position"]).dropna().drop_duplicates("gsis_id")
    p = read("pbp", y, ["season_type", "game_id", "play_id", "defteam", "qb_dropback", *["down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "xpass"]])
    p = p[(p.season_type == "REG") & (p.qb_dropback == 1)]
    part = read("participation", y, ["nflverse_game_id", "play_id", "defense_players", "was_pressure"]).rename(columns={"nflverse_game_id": "game_id"})
    p = p.merge(part, on=["game_id", "play_id"]).dropna(subset=["was_pressure", "defense_players", *["down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "xpass"]])
    p["was_pressure"] = p.was_pressure.astype(float)
    for name, spots in (("end", ["DE", "OLB", "EDGE"]), ("tackle", ["DT", "NT"])):
        men = ros[ros.depth_chart_position.isin(spots)].gsis_id
        stars = set(made.reindex(men).fillna(0).sort_values(ascending=False, kind="stable").head(40).index)
        for (game, team), g in p.groupby(["game_id", "defteam"]):
            g = g.sort_values("play_id")
            on = [set(s.split(";")) for s in g.defense_players]
            for man in stars & set().union(*on):
                here = np.array([man in s for s in on])
                a, b = np.flatnonzero(here)[[0, -1]]
                off = ~here[a : b + 1]
                if 0.10 <= off.mean() <= 0.60:
                    rows.append(pd.DataFrame({"g": name, "game": game, "k": man + game, "t": off.astype(float), "y": g.was_pressure.to_numpy()[a : b + 1]}).join(g[["down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "xpass"]].iloc[a : b + 1].reset_index(drop=True)))
x = pd.concat(rows)
rng = np.random.default_rng(2)
for name, v in x.groupby("g"):
    cols = ["t", "y", *["down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "xpass"]]
    M = (v[cols] - v.groupby("k")[cols].transform("mean")).to_numpy()
    C = M[:, 2:]
    raw = (M[:, 0] * M[:, 1]).sum() / (M[:, 0] ** 2).sum()
    t = pd.Series(M[:, 0] - C @ np.linalg.lstsq(C, M[:, 0], rcond=None)[0], index=v.index)
    r = pd.Series(M[:, 1] - C @ np.linalg.lstsq(C, M[:, 1], rcond=None)[0], index=v.index)
    print(f"{name}s, no situation held: gap {100 * raw:+.2f} points")
    flat = (t * r).sum() / (t**2).sum()
    infl = t * (r - flat * t)
    ses = []
    for _ in range(50):
        third = rng.integers(0, 3, len(v))
        a, b = third == 0, third == 1
        d = infl * a / (t**2 * a).sum() - infl * b / (t**2 * b).sum()
        ses.append(np.sqrt((d.groupby(v.game).sum() ** 2).sum()))
    se = float(np.mean(ses))
    print(f"{name}s: {v.k.nunique():,} man-games; flat gap 2021-2024, situation held, {100 * flat:+.2f} points of pressure (95% +/- {196 * np.sqrt(((infl.groupby(v.game).sum() / (t**2).sum()) ** 2).sum()):.2f}); "
          f"a third against a third is read to +/- {196 * se:.2f} points, so a true difference of 1.3 would be found about {100 * 0.5 * (1 + __import__('math').erf((0.013 / se - 1.96) / 2**0.5)):.0f}% of the time")
