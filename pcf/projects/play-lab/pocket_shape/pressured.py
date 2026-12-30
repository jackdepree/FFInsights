"""What real quarterbacks did under pressure, 2021-2024, four rushers, screens left out (the 26%'s
sample). ``python pressured.py`` prints the table and writes pressured.json."""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import polars as pl

DATA = Path(os.environ["PCF_DATA_DIR"]) / "raw" / "nflverse"
SEASONS = (2021, 2022, 2023, 2024)
MAIN = (2023, 2024)  # the only seasons that keep scrambles with their rushers
EDGES = [0, 2.0, 2.5, 3.0, 4.0, 99]
KINDS = ["sack", "scramble", "throwaway", "thrown"]


def read(table: str, season: int) -> pl.DataFrame:
    return pl.read_parquet(next((DATA / table / f"season={season}").glob("*.parquet")))


def plays(season: int) -> pl.DataFrame:
    pbp = read("pbp", season).filter(
        (pl.col("season_type") == "REG") & (pl.col("qb_dropback") == 1) & (pl.col("qb_spike") == 0)
        & (pl.col("qb_kneel") == 0) & pl.col("down").is_not_null() & (pl.col("play_type") != "no_play")
    ).with_columns(pl.col("play_id").cast(pl.Int64))
    part = read("participation", season).rename({"nflverse_game_id": "game_id"}).with_columns(pl.col("play_id").cast(pl.Int64))
    j = pbp.join(part.select("game_id", "play_id", "number_of_pass_rushers", "was_pressure", "time_to_throw"),
                 on=["game_id", "play_id"], how="inner", validate="1:1")
    if season >= 2022:
        ftn = read("ftn_charting", season).rename({"nflverse_game_id": "game_id", "nflverse_play_id": "play_id"})
        ftn = ftn.with_columns(pl.col("play_id").cast(pl.Int64)).select("game_id", "play_id", "is_throw_away", "is_qb_out_of_pocket")
        j = j.join(ftn, on=["game_id", "play_id"], how="left", validate="1:1")
    else:
        j = j.with_columns(is_throw_away=pl.lit(None, pl.Boolean), is_qb_out_of_pocket=pl.lit(None, pl.Boolean))
    behind = (pl.col("sack") == 0) & (pl.col("qb_scramble") == 0) & (pl.col("air_yards") < 0).fill_null(False)
    j = j.filter((pl.col("number_of_pass_rushers") == 4) & (pl.col("was_pressure").is_not_null() | (pl.col("sack") == 1)) & ~behind)
    pressure = pl.col("was_pressure").cast(pl.Float64).fill_null(0).eq(1) | (pl.col("sack") == 1)
    return j.select(
        season=pl.lit(season),
        pressure=pressure,
        kind=pl.when(pl.col("sack") == 1).then(pl.lit("sack")).when(pl.col("qb_scramble") == 1).then(pl.lit("scramble"))
        .when(pl.col("is_throw_away").fill_null(False)).then(pl.lit("throwaway")).otherwise(pl.lit("thrown")),
        time=pl.col("time_to_throw").cast(pl.Float64).fill_nan(None),
        out=pl.col("is_qb_out_of_pocket"),
    )


def main() -> None:
    d = pl.concat([plays(s) for s in SEASONS])
    res = {}
    for s in SEASONS:
        x = d.filter(pl.col("season") == s)
        p = x.filter("pressure")
        share = {k: float((p["kind"] == k).mean()) for k in KINDS}
        print(s, f"dropbacks {x.height}, pressure {100 * x['pressure'].mean():.1f}%, sacks per pressure {100 * share['sack']:.1f}%",
              {k: round(100 * v, 1) for k, v in share.items()}, "(no throwaway flag)" if s == 2021 else "")
    for name, x in (("pressured", d.filter("pressure")), ("clean", d.filter(~pl.col("pressure")))):
        x = x.filter(pl.col("season").is_in(MAIN))
        res[name] = {}
        print(f"\n{name}, 2023-2024, n {x.height}")
        print("  kind        share  has time  time 25/50/75     out of pocket | share of that kind by time: <2, 2-2.5, 2.5-3, 3-4, 4+")
        for k in KINDS:
            y = x.filter(pl.col("kind") == k)
            if not y.height:
                continue
            t = y["time"].drop_nulls().to_numpy()
            h = np.histogram(t, EDGES)[0] / max(len(t), 1)
            q = np.percentile(t, (25, 50, 75)) if len(t) else [np.nan] * 3
            res[name][k] = dict(share=y.height / x.height, timed=len(t) / y.height, q=np.round(q, 2).tolist(), by_time=np.round(h, 3).tolist())
            print(f"  {k:10} {100 * y.height / x.height:5.1f}%  {100 * len(t) / y.height:6.0f}%   {np.round(q, 2)}   {100 * y['out'].cast(pl.Float64).mean():5.0f}%  | {np.round(100 * h).astype(int).tolist()}")
        t = x["time"].drop_nulls().to_numpy()
        res[name]["all_by_time"] = (np.histogram(t, EDGES)[0] / len(t)).round(3).tolist()
    Path("pressured.json").write_text(json.dumps(res))


if __name__ == "__main__":
    main()
