"""Test 1's deciding numbers again, sharing no code with common.py (RULES.md, "Method")."""

from itertools import permutations

import numpy as np
import pandas as pd

from pcf.config import load_config

RAW = load_config().zone("raw") / "nflverse"
KEY = ["game_id", "play_id"]


def season(y: int) -> pd.DataFrame:
    p = pd.read_parquet(
        RAW / f"pbp/season={y}/play_by_play_{y}.parquet",
        columns=[
            "game_id", "play_id", "season_type", "play_type", "pass_attempt", "sack", "qb_spike",
            "two_point_attempt", "qb_hit", "passer_player_id", "down", "ydstogo", "yardline_100",
            "qtr", "score_differential", "shotgun", "epa", "air_yards", "half_seconds_remaining",
        ],
    )
    p = p[
        (p.season_type == "REG") & (p.play_type == "pass") & (p.pass_attempt == 1) & (p.sack == 0)
        & (p.qb_spike == 0) & (p.two_point_attempt == 0)
    ].dropna(subset=["down", "epa", "passer_player_id"])
    f = pd.read_parquet(RAW / f"ftn_charting/season={y}/ftn_charting_{y}.parquet").drop(
        columns=["season", "week"], errors="ignore"
    )
    f = f.rename(columns={"nflverse_game_id": "game_id", "nflverse_play_id": "play_id"})
    q = pd.read_parquet(
        RAW / f"participation/season={y}/pbp_participation_{y}.parquet",
        columns=[
            "nflverse_game_id", "play_id", "time_to_throw", "number_of_pass_rushers",
            "defenders_in_box",
        ],
    ).rename(columns={"nflverse_game_id": "game_id"})
    for t in (p, f, q):
        t["play_id"] = t.play_id.astype(int)
    return p.merge(f, on=KEY).merge(q, on=KEY, how="left")


def main():
    d = pd.concat([season(y) for y in (2022, 2023, 2024)], ignore_index=True)
    d["away"] = d.is_throw_away.astype(int)
    live = d.away == 0
    print("thrown balls with no air yards, counted as 20+ (as common.py does):",
          int((live & d.air_yards.isna()).sum()))
    deep = pd.cut(d.air_yards, [-199, -0.5, 9.5, 19.5, 199], labels=False).fillna(3)
    d["depth"] = deep.where(live, -1)
    d["dec"] = d.is_interception_worthy.astype(int).where(live, 0)
    d["bad"] = (~d.is_catchable_ball.astype(bool)).astype(int).where(live, 0)
    cell = d.depth.astype(int).astype(str) + d.dec.astype(str) + d.bad.astype(str)

    def band(x, edges):
        return pd.cut(x, [-1e9, *edges, 1e9], right=False, labels=False).fillna(-1).astype(int)

    c = pd.DataFrame(
        {
            "dd": d.down.astype(int) * 10 + band(d.ydstogo, [4, 7, 11]),
            "yl": band(d.yardline_100, [11, 21, 51, 81]),
            "q": d.qtr.astype(int),
            "sc": band(d.score_differential, [-16, -8, -3, 0, 1, 4, 9, 17]),
            "sg": d.shotgun.astype(int),
            "rush": d.number_of_pass_rushers.fillna(-1).clip(-1, 6).astype(int),
            "blitz": d.n_blitzers.fillna(0).clip(upper=2).astype(int),
            "box": d.defenders_in_box.fillna(-1).map(lambda v: -1 if v < 0 else min(max(v, 5), 8)),
            "late": (d.half_seconds_remaining <= 120).astype(int),
            "ttt": band(d.time_to_throw, [2, 2.5, 3, 3.5, 4]),
        }
    )
    ctrl = pd.get_dummies(c.astype(str), drop_first=True).astype(float)
    cells = pd.get_dummies(cell).astype(float)
    group = [d.game_id, d.passer_player_id]

    def centre(t):
        return t - t.groupby(group).transform("mean")

    x = centre(pd.concat([d.qb_hit.rename("hit").astype(float), ctrl], axis=1)).to_numpy()
    y = centre(d.epa).to_numpy()
    s = centre(cells).to_numpy()
    solve = np.linalg.pinv(x.T @ x) @ x.T
    total = (solve @ y)[0]
    dp = pd.Series((solve @ s)[0], index=cells.columns)
    full = np.column_stack([x, s[:, 1:]])
    beta = np.linalg.lstsq(full, y, rcond=None)[0]
    worth = pd.Series(np.concatenate([[0], beta[x.shape[1] :]]), index=cells.columns)
    p1 = cells[d.qb_hit == 1].mean()
    p0 = (p1 - dp).clip(lower=0)
    p0 /= p0.sum()

    labels = pd.DataFrame(
        [(k, k[:-2], k[-2], k[-1]) for k in cells.columns], columns=["k", "depth", "dec", "bad"]
    ).set_index("k")

    def parts(p):
        t = labels.assign(p=p)
        thrown = t[t.depth != "-1"].copy()
        pa = 1 - thrown.p.sum()
        thrown["p"] /= thrown.p.sum()
        pd_ = thrown.groupby("depth").p.transform("sum")
        pdd = thrown.groupby(["depth", "dec"]).p.transform("sum")
        return pa, pd_, pdd / pd_, thrown.p / pdd

    a, b = parts(p0), parts(p1)

    def value(on):
        pa, *f = [b[i] if i in on else a[i] for i in range(4)]
        joint = f[0] * f[1] * f[2]
        away = worth[[k for k in worth.index if labels.depth[k] == "-1"]].iloc[0]
        return (1 - pa) * (joint * worth[joint.index]).sum() + pa * away

    names = ["away", "depth", "decision", "throw"]
    part = dict.fromkeys(names, 0.0)
    orders = list(permutations(range(4)))
    for order in orders:
        on: set[int] = set()
        for i in order:
            before = value(on)
            on.add(i)
            part[names[i]] += (value(on) - before) / len(orders)
    print(f"throws {len(d)}, hit {int(d.qb_hit.sum())}")
    print(f"total {total:+.4f}")
    for k, v in part.items():
        print(f"{k:9s} {v:+.4f}")
    print(f"rest      {total - dp @ worth:+.4f}")


if __name__ == "__main__":
    main()
