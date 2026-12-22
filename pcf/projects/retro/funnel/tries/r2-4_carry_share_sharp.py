"""Sharp carry split: each player's last-8 share of team carries, squared before the split, so the back who takes most of the carries keeps more of them. Adds the difference from the plain carry split."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    r = now.with_columns(ca=c("c_sh_r8").fill_null(0.0) * p)
    r = r.with_columns(sq=c("ca") ** 2)
    r = r.with_columns(
        lin=c("ca") / c("ca").sum().over(["team", "game_id"]).clip(1e-9),
        sharp=c("sq") / c("sq").sum().over(["team", "game_id"]).clip(1e-9),
    )
    return r.select("gsis_id", "game_id", c_sharp_carry=(c("sharp") - c("lin")) * c("team_carries_fc"))
