"""The deciding numbers again, sharing no code with team.py or fit.py."""

import os
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(os.environ["PCF_DATA_DIR"]) / "raw" / "nflverse" / "pbp"
COLS = [
    "game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "series",
    "play_type", "down", "ydstogo", "yardline_100", "yards_gained", "qb_dropback", "qb_scramble",
    "qb_kneel", "qb_spike", "aborted_play", "two_point_attempt", "first_down_rush",
    "first_down_pass", "rush_touchdown", "pass_touchdown", "epa",
]


def load() -> pd.DataFrame:
    d = pd.concat(
        pd.read_parquet(RAW / f"season={y}" / f"play_by_play_{y}.parquet", columns=COLS)
        for y in range(2016, 2025)
    )
    d = d[(d.season_type == "REG") & d.play_type.isin(["run", "pass"])]
    d = d[d.two_point_attempt == 0].dropna(subset=["down", "posteam", "epa", "series"])
    d = d.sort_values(["game_id", "play_id"]).reset_index(drop=True)
    d["run"] = (
        (d.play_type == "run") & (d.qb_dropback == 0) & (d.qb_scramble == 0) & (d.qb_kneel == 0)
        & (d.aborted_play == 0) & d.yards_gained.notna()
    )
    d["drop"] = (d.qb_dropback == 1) & (d.qb_spike == 0)
    d["got"] = d[
        ["first_down_rush", "first_down_pass", "rush_touchdown", "pass_touchdown"]
    ].max(axis=1)
    zone = np.searchsorted([11, 21, 51, 81], d.yardline_100, side="right")
    r = d[d.run]
    usual = r.groupby([r.season, r.down, r.ydstogo.clip(upper=15), zone[d.run]]).yards_gained
    d["over"] = (r.yards_gained - usual.transform("mean")).clip(upper=20)
    cell = d.down * 100 + d.ydstogo.clip(upper=20)
    d["usual"] = cell.map(d[d["drop"]].groupby(cell[d["drop"]]).got.mean())
    return d


def main():
    d = load()
    key = ["season", "posteam"]
    games = d[[*key, "game_id", "week"]].drop_duplicates().sort_values([*key, "week"])
    games["half"] = games.groupby(key).cumcount() % 2
    d = d.merge(games[[*key, "game_id", "half"]], on=[*key, "game_id"], how="left")
    by = [*key, "half"]
    drop = d[d["drop"]]

    s = d.groupby([*by, "game_id", "series"]).agg(
        first=("down", "min"), last=("down", "max"), got=("got", "max")
    )
    s = s[s["first"] == 1]
    s = ((s["last"] < 3) & (s.got == 1)).astype(float).rename("early")
    ran = d.run.groupby([d.game_id, d.posteam]).cumsum()

    y = pd.DataFrame(
        {
            "total": drop.groupby(by).got.mean(),
            "distance": drop.groupby(by).usual.mean(),
            "third": d[d.down == 3].groupby(by).ydstogo.mean(),
            "later": drop[drop.down >= 2].groupby(by).ydstogo.mean(),
            "early": s.groupby(by).mean(),
            "opening": d[d["drop"] & (ran == 0)].groupby(by).got.mean(),
        }
    )
    run = d[d.run].groupby(by).over.mean()
    first_pass = drop[drop.down == 1].groupby(by).epa.mean()
    early_snaps = d[d.down.isin([1, 2]) & (d.run | d["drop"])]
    y["run_rate"] = early_snaps.groupby(by).run.mean()

    # the defenses faced, as their other games show them; and the opponent's own passing
    faced = games.merge(d[["game_id", "posteam", "defteam"]].drop_duplicates())
    for col, frame, value in (("def_pass", drop, "got"), ("def_run", d[d.run], "over")):
        per = frame.groupby(["season", "defteam", "game_id"])[value].agg(["sum", "count"])
        tot = per.groupby(level=[0, 1]).transform("sum")
        other = (tot["sum"] - per["sum"]) / (tot["count"] - per["count"])
        faced = faced.join(other.rename(col), on=["season", "defteam", "game_id"])
    theirs = drop.groupby(["game_id", "posteam"]).got.mean().rename("opponent")
    faced = faced.join(theirs, on=["game_id", "defteam"])
    y = y.join(faced.groupby(by)[["def_pass", "def_run", "opponent"]].mean())

    targets = ["total", "distance", "third", "later", "early", "opponent", "opening"]
    slopes = []
    for k in (0, 1):
        t = y.xs(1 - k, level="half").copy()
        x = run.xs(k, level="half")
        t["x"] = (x - x.mean()) / x.std()
        t["first_pass"] = first_pass.xs(k, level="half")
        t = t.reset_index()
        z = pd.concat(
            [
                t[["x", "run_rate", "first_pass", "def_pass", "def_run"]],
                pd.get_dummies(t.season, dtype=float),
                pd.get_dummies(t.posteam, drop_first=True, dtype=float),
            ],
            axis=1,
        ).to_numpy(float)
        v = t[targets].fillna(t[targets].mean()).to_numpy(float)
        slopes.append(np.linalg.lstsq(z, v, rcond=None)[0][0])
    mean = (slopes[0] + slopes[1]) / 2
    print("rows", len(y) // 2)
    for name, value in zip(targets, mean, strict=True):
        print(f"{name:9s} {value:+.4f}   (directions {slopes[0][targets.index(name)]:+.4f} "
              f"{slopes[1][targets.index(name)]:+.4f})")
    a, b = run.xs(0, level="half"), run.xs(1, level="half")
    print("half to half correlation of run quality:", round(float(np.corrcoef(a, b)[0, 1]), 3))
    within = [v - v.groupby(level="posteam").transform("mean") for v in (a, b)]
    print("same, franchise held:", round(float(np.corrcoef(*within)[0, 1]), 3))


if __name__ == "__main__":
    main()
