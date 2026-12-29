"""Separate rebuild of the deciding real numbers, in pandas, sharing no code with real.py.

``python check.py four`` any time; ``python check.py all`` only once 3/5/6 are open.
"""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(os.environ["PCF_DATA_DIR"])
RAW = DATA / "raw" / "nflverse"


def season(year):
    pbp = pd.read_parquet(next((RAW / "pbp" / f"season={year}").glob("*.parquet")))
    part = pd.read_parquet(next((RAW / "participation" / f"season={year}").glob("*.parquet")))
    pbp = pbp[pbp.season_type == "REG"]
    pbp = pbp[(pbp.qb_dropback == 1) & (pbp.play_type != "no_play") & pbp.down.notna()]
    pbp = pbp[(pbp.qb_spike != 1) & (pbp.qb_kneel != 1)]
    part = part.rename(columns={"nflverse_game_id": "game_id"})
    for t in (pbp, part):
        t["key"] = t.game_id + ":" + t.play_id.astype(int).astype(str)
    df = pbp.merge(
        part[["key", "number_of_pass_rushers", "was_pressure", "time_to_throw"]], on="key"
    )
    sack = df.sack == 1
    df = df[sack | df.was_pressure.notna()].copy()
    df["sk"] = df.sack == 1
    df["pr"] = df.sk | (df.was_pressure.astype(float) == 1)
    df["t"] = np.where(~df.sk & (df.qb_scramble != 1), df.time_to_throw.astype(float), np.nan)
    df["cell"] = list(zip(np.minimum(df.down, 3), np.searchsorted([3, 7], df.ydstogo), strict=True))
    return df


def stats(d, mix=None):
    w = np.ones(len(d))
    if mix is not None:
        own = d.cell.value_counts(normalize=True)
        w = d.cell.map(mix / own).to_numpy()
    out = [np.average(d.pr, weights=w), np.average(d.sk, weights=w)]
    for lo, hi in [(0, 2), (2, 2.5), (2.5, 3), (3, 4), (4, 99)]:
        m = ((d.t >= lo) & (d.t < hi)).to_numpy()
        out.append(np.average(d.pr.to_numpy()[m], weights=w[m]))
    return np.array(out)


def main(what):
    df = pd.concat([season(2023), season(2024)])
    four = df[df.number_of_pass_rushers == 4]
    mine = stats(four)
    tune = json.loads((DATA / "interim" / "play_lab" / "tune.json").read_text())
    print("four: n", len(four), "vs", tune["n"], "| largest gap, points",
          round(float(100 * np.abs(mine - tune["target"]).max()), 4))
    if what == "all":
        mix = four.cell.value_counts(normalize=True)
        rep = json.loads((DATA / "interim" / "play_lab" / "forecast.json").read_text())
        gap = []
        for n in (3, 5, 6):
            d = df[df.number_of_pass_rushers == n]
            got = stats(d, mix)
            saved = rep["numbers"][str(n)]
            print(n, "rushers: n", len(d), "vs", saved["n"], "| largest gap, points",
                  round(float(100 * np.abs(got - saved["real"]).max()), 4))
            line = np.minimum(mine * n / 4, 1)
            gap.append([abs(saved["sim"][0] - got[0]), abs(mine[0] - got[0]), abs(line[0] - got[0])])
        print("average pressure-rate gap, points (sim, same as four, line):",
              np.round(100 * np.mean(gap, 0), 2))


if __name__ == "__main__":
    main(sys.argv[1])
