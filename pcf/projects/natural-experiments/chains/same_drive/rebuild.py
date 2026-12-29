"""The deciding numbers again, sharing no code with sd.py: same series, 2016-2024 and 2022-2024."""

import os
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(os.environ["PCF_DATA_DIR"]) / "raw" / "nflverse"
YEARS = range(2016, 2025)
COLS = [
    "game_id", "play_id", "season", "season_type", "posteam", "series", "play_type", "down",
    "ydstogo", "yardline_100", "yards_gained", "qb_dropback", "qb_scramble", "qb_kneel",
    "qb_spike", "aborted_play", "two_point_attempt", "first_down_rush", "first_down_pass",
    "rush_touchdown", "pass_touchdown", "score_differential", "qtr", "shotgun", "epa",
]


def load() -> pd.DataFrame:
    frames = []
    for y in YEARS:
        d = pd.read_parquet(RAW / "pbp" / f"season={y}" / f"play_by_play_{y}.parquet", columns=COLS)
        d = d[(d.season_type == "REG") & d.play_type.isin(["run", "pass"])]
        d = d[(d.two_point_attempt == 0)].dropna(subset=["down", "posteam", "epa", "series"])
        box = pd.read_parquet(
            RAW / "participation" / f"season={y}" / f"pbp_participation_{y}.parquet",
            columns=["nflverse_game_id", "play_id", "defenders_in_box"],
        ).set_index(["nflverse_game_id", "play_id"])
        d = d.join(box, on=["game_id", "play_id"])
        d["fake"] = np.nan
        if y >= 2022:
            f = pd.read_parquet(
                RAW / "ftn_charting" / f"season={y}" / f"ftn_charting_{y}.parquet",
                columns=["nflverse_game_id", "nflverse_play_id", "is_play_action"],
            ).set_index(["nflverse_game_id", "nflverse_play_id"])
            d["fake"] = d[["game_id", "play_id"]].join(f, on=["game_id", "play_id"]).is_play_action
            d["fake"] = d.fake.astype(float)
        frames.append(d)
    d = pd.concat(frames, ignore_index=True).sort_values(["game_id", "play_id"])
    d = d.reset_index(drop=True)
    d.loc[d.defenders_in_box <= 0, "defenders_in_box"] = np.nan
    d["got"] = d[
        ["first_down_rush", "first_down_pass", "rush_touchdown", "pass_touchdown"]
    ].max(axis=1)
    return d


def demeaned(frame: pd.DataFrame, group: pd.Series) -> np.ndarray:
    return (frame - frame.groupby(group).transform("mean")).to_numpy(float)


def coef(z: np.ndarray, k: int) -> np.ndarray:
    """Coefficients of the last column on the others; the first k are returned."""
    return np.linalg.lstsq(z[:, :-1], z[:, -1], rcond=None)[0][:k]


def main():
    d = load()
    run = (
        (d.play_type == "run") & (d.qb_dropback == 0) & (d.qb_scramble == 0) & (d.qb_kneel == 0)
        & (d.aborted_play == 0) & d.yards_gained.notna()
    )
    drop = (d.qb_dropback == 1) & (d.qb_spike == 0)
    zone = pd.cut(d.yardline_100, [-1, 10, 20, 50, 80, 101], labels=False)
    far = d.ydstogo.clip(upper=15)
    spot = d[run].groupby([d.season[run], d.down[run], far[run], zone[run]]).yards_gained
    d.loc[run, "over"] = d.yards_gained[run] - spot.transform("mean")

    drops = d[drop].copy()
    drops["cell"] = drops.down * 100 + drops.ydstogo.clip(upper=20)
    drops["usual"] = drops.groupby("cell").got.transform("mean")
    for col, new in (("defenders_in_box", "box_x"), ("fake", "fake_x")):
        drops[new] = drops[col] - drops.groupby(["season", "cell"])[col].transform("mean")

    first = d[run & d.down.isin([1, 2])].groupby(["game_id", "posteam", "series"]).head(1).copy()
    first["x"] = first.over / first.over.std()
    first["zone"] = zone[first.index]
    after = first.merge(
        drops[["game_id", "posteam", "series", "play_id", "got", "usual", "box_x", "fake_x"]],
        on=["game_id", "posteam", "series"], suffixes=("", "_2"),
    )
    after = after[after.play_id_2 > after.play_id].sort_values(["game_id", "play_id_2"])
    after = after.groupby(["game_id", "posteam", "series"]).head(1)
    after = after[after.got == 0]

    for label, years in (("2016-2024", list(YEARS)), ("2022-2024", [2022, 2023, 2024])):
        s = after[after.season.isin(years) & after.box_x.notna()]
        if years[0] == 2022:
            s = s[s.fake_x.notna()]
        far_run = s.ydstogo.clip(upper=16).astype(int)
        far_run = far_run.where(far_run <= 10, np.where(far_run <= 15, 11, 16))
        held = pd.concat(
            [
                pd.get_dummies(x, drop_first=True, dtype=float)
                for x in (
                    s.down * 100 + far_run,
                    s.zone,
                    pd.cut(s.score_differential.fillna(0),
                           [-99, -17, -9, -4, -1, 0, 3, 8, 16, 99], labels=False),
                    s.qtr,
                    s.shotgun,
                    s.defenders_in_box.fillna(-1).clip(upper=9).replace({1: 5, 0: 5}).clip(lower=-1)
                    .where(lambda v: v < 0, lambda v: v.clip(lower=5)),
                )
            ],
            axis=1,
        )
        group = s.game_id + "|" + s.posteam
        slope = {}
        for target in ("got_2", "usual", "box_x", "fake_x"):
            frame = pd.concat([s.x, held.set_axis(range(held.shape[1]), axis=1), s[target]], axis=1)
            slope[target] = coef(demeaned(frame.fillna(0), group), 1)[0]

        # what one more man, or a fake, is worth with down and distance held
        cols = ["defenders_in_box"] + (["fake"] if years[0] == 2022 else [])
        r = drops[drops.season.isin(years)].dropna(subset=cols)
        cells = pd.get_dummies(r.cell, drop_first=True, dtype=float)
        frame = pd.concat([r[cols], cells, r.got], axis=1)
        worth = coef(demeaned(frame, r.game_id + "|" + r.posteam), len(cols))

        print(f"\n{label}: rows {len(s)}, offense-games {group.nunique()}")
        print(f"total {slope['got_2']:+.4f}   distance {slope['usual']:+.4f}")
        print(f"box {slope['box_x'] * worth[0]:+.5f} (one man {worth[0]:+.4f})")
        if years[0] == 2022:
            print(f"play action {slope['fake_x'] * worth[1]:+.5f} (a fake {worth[1]:+.4f})")


if __name__ == "__main__":
    main()
