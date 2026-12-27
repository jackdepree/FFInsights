"""The second build of the third reading's deciding weights and shares, on rebuild.py's own loading
and fitting (pandas; nothing from common.py)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import rebuild as R


def block(years):
    out = []
    for y in years:
        r = R.load("rosters", y, ["gsis_id", "position"]).dropna()
        pos = r.groupby("gsis_id").position.agg(lambda s: s.mode().sort_values().iloc[0])
        p = R.load("pbp", y, ["season_type", "posteam", "play_type", "epa", "two_point_attempt", "qb_scramble",
                              "aborted_play", "down", "ydstogo", "yardline_100", "rusher_player_id"])  # fmt: skip
        p = p[(p.season_type == "REG") & (p.play_type == "run") & p.epa.notna() & (p.two_point_attempt.fillna(0) == 0)
              & (p.aborted_play.fillna(0) == 0) & (p.qb_scramble.fillna(0) == 0)
              & p.rusher_player_id.isin(set(pos[pos.isin(["RB", "FB", "HB"])].index))]  # fmt: skip
        out.append(p.assign(season=y))
    x = pd.concat(out, ignore_index=True).rename(columns={"rusher_player_id": "pid", "posteam": "team"})
    cells = pd.DataFrame({
        "d": x.down.fillna(1).astype(int).astype(str),
        "tg": pd.cut(x.ydstogo, [-np.inf, 1, 2, 3, 6, 9, 10, np.inf]).astype(str),
        "yl": pd.cut(x.yardline_100, [-np.inf, 1, 2, 5, 10, 20, 50, 80, np.inf]).astype(str),
    })  # fmt: skip
    X = np.column_stack([np.ones(len(x)), pd.get_dummies(cells).to_numpy(float)])
    pen = 5.0 * np.eye(X.shape[1])
    pen[0, 0] = 0
    season, team, epa = x.season.to_numpy(), x.team.to_numpy(), x.epa.to_numpy()
    res = np.empty(len(x))

    def fit(m):
        return np.linalg.solve(X[m].T @ X[m] + pen, X[m].T @ epa[m])

    for y in years:
        if y > years[0]:
            res[season == y] = epa[season == y] - X[season == y] @ fit(season < y)
        else:
            for t in np.unique(team[season == y]):
                m = (season == y) & (team == t)
                res[m] = epa[m] - X[m] @ fit((season == y) & (team != t))
    return x.assign(res=res)


def main():
    old, new = block(list(range(1999, 2016))), block(list(range(2016, 2025)))
    for name, x in (("1999-2015", old), ("2016-2024", new), ("pooled", pd.concat([old, new], ignore_index=True))):
        R.YEARS = sorted(x.season.unique())
        st = R.stint_table(x)
        print(f"## {name}")
        R.deciding(R.season_table(st))
        R.share(st)


if __name__ == "__main__":
    main()
