"""Memory: his share when he plays, times how often he has played in his team's last eight games."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    when_played = (
        past.filter(c("played"))
        .group_by("gsis_id")
        .agg(
            t_p=(c("targets") / c("team_targets").clip(1)).tail(8).mean(),
            c_p=(c("carries") / c("team_carries").clip(1)).tail(8).mean(),
        )
    )
    avail = past.group_by("gsis_id").agg(
        a=c("played").cast(pl.Float64).tail(8).mean(),
    )
    r = now.join(when_played, on="gsis_id", how="left", maintain_order="left")
    r = r.join(avail, on="gsis_id", how="left", maintain_order="left")
    a = c("a").fill_null(1.0)
    t_s = a * c("t_p").fill_null(c("t_sh_r8"))
    c_s = a * c("c_p").fill_null(c("c_sh_r8"))
    return r.select(
        "gsis_id", "game_id",
        t_avail=(t_s - c("t_sh_r8")) * c("team_targets_fc"),
        c_avail=(c_s - c("c_sh_r8")) * c("team_carries_fc"),
    )
