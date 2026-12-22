"""Backfield flow: each back's expected lost carries (his chance of being out times his last-8 carry share) go to the other backs of his team, in proportion to their own last-8 carry shares."""

import polars as pl

c = pl.col
ROOM = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    nw = now.with_columns(
        xo=(1 - c("p_active").fill_null(1.0)).clip(0.0, 1.0),
        cs8=c("c_sh_r8").fill_null(0.0),
    )
    rb = nw.filter(c("pos") == "RB").with_columns(lost=c("xo") * c("cs8"))
    rb = rb.with_columns(
        L=c("lost").sum().over(ROOM),
        S=c("cs8").sum().over(ROOM),
    ).with_columns(
        others_lost=c("L") - c("lost"),
        others_S=(c("S") - c("cs8")).clip(1e-9),
    ).with_columns(
        c_flow=c("others_lost") * c("cs8") / c("others_S") * c("team_carries_fc"),
    )
    r = now.join(
        rb.select("gsis_id", "game_id", "c_flow"), on=["gsis_id", "game_id"], how="left", maintain_order="left"
    )
    return r.select("gsis_id", "game_id", c_flow=c("c_flow").fill_null(0.0))
