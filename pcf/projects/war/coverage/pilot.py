"""The pilot sheet (RULES.md): 40 throws of 2024 for a person to look at, and the table's
guess apart.

Run from pcf/: python -u projects/war/coverage/pilot.py
"""

import numpy as np
import polars as pl
from common import HERE, OUT, c, one


def main():
    t = pl.read_parquet(OUT / "throws.parquet").filter(c("season") == 2024)
    p = pl.read_parquet(OUT / "probs.parquet").filter(c("season") == 2024)
    spread = (
        p.group_by("row")
        .agg(h=-(c("p") * (c("p") + 1e-12).log()).sum(), top=c("p").max())
        .join(t, on="row")
    )
    spread = spread.sort(["h", "game_id", "play_id"], descending=[True, False, False])
    unsure = spread.filter(pl.int_range(pl.len()).over("game_id") < 2).head(32)
    rest = spread.join(unsure.select("row"), on="row", how="anti").sort("game_id", "play_id")
    rng = np.random.default_rng(2024)
    pick = pl.concat(
        [
            unsure.with_columns(why=pl.lit("unsure")),
            rest[np.sort(rng.choice(rest.height, 8, replace=False)).tolist()].with_columns(
                why=pl.lit("random")
            ),
        ]
    )
    pick = pick[rng.permutation(pick.height).tolist()].with_row_index("no", offset=1)

    pbp = pl.read_parquet(
        one("pbp", 2024),
        columns=["game_id", "play_id", "home_team", "away_team", "receiver_player_name"],
    )
    pbp = pbp.with_columns(c("play_id").cast(pl.Int64))
    pick = pick.join(pbp, on=["game_id", "play_id"], how="left", maintain_order="left")
    names = (
        pl.read_parquet(one("rosters", 2024), columns=["gsis_id", "full_name"])
        .drop_nulls()
        .unique("gsis_id")
    )
    sheet = pick.select(
        "no",
        "season",
        "week",
        teams=c("away_team") + " at " + c("home_team"),
        quarter=c("qtr").cast(pl.Int64),
        clock=c("time"),
        down_and_distance=c("down").cast(pl.Int64).cast(pl.String)
        + " and "
        + c("ydstogo").cast(pl.Int64).cast(pl.String),
        offense=c("posteam"),
        receiver=c("receiver_player_name"),
        **{
            k: pl.lit("")
            for k in (
                "beaten defender",
                "safety help (yes/no/can't tell)",
                "who is at fault",
                "seconds taken",
            )
        },
    )
    sheet = sheet.rename({"down_and_distance": "down and distance"})
    sheet.write_csv(HERE / "pilot_sheet.csv", line_terminator="\r\n")

    guess = p.join(pick.select("no", "row"), on="row").join(
        names, left_on="pid", right_on="gsis_id", how="left"
    )
    guess = (
        guess.sort(["no", "p"], descending=[False, True])
        .with_columns(rank=pl.int_range(pl.len()).over("no") + 1)
        .filter(c("rank") <= 3)
    )
    key = (
        guess.join(pick.select("no", "why", "game_id", "play_id"), on="no")
        .select(
            "no",
            "why",
            "game_id",
            "play_id",
            "rank",
            defender=c("full_name"),
            position=c("grp"),
            chance=c("p").round(3),
        )
        .sort("no", "rank")
    )
    key.write_csv(HERE / "pilot_key.csv", line_terminator="\r\n")
    print(
        sheet.height,
        "throws;",
        pick["game_id"].n_unique(),
        "games; unsure top chance",
        f"{unsure['top'].mean():.0%}",
        "random",
        f"{pick.filter(c('why') == 'random')['top'].mean():.0%}",
    )
    print(pick.group_by("why").agg(air=c("air_yards").mean(), complete=c("comp").mean()))
    print(sheet.head(4))


if __name__ == "__main__":
    main()
