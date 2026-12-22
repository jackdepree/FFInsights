"""Changes, not levels: his usual share of team targets and carries (last 8 games), moved half-way toward his latest game's share."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played") & (c("team_targets") > 0) & (c("team_carries") > 0)).with_columns(
        st=c("targets") / c("team_targets"),
        sk=c("carries") / c("team_carries"),
    )
    sh = p.group_by("gsis_id").agg(
        t_m=c("st").tail(8).mean(),
        t_last=c("st").last(),
        k_m=c("sk").tail(8).mean(),
        k_last=c("sk").last(),
    )
    r = now.join(sh, on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id",
        "game_id",
        t_chg=(c("t_m") + 0.5 * (c("t_last") - c("t_m"))) * c("team_targets_fc"),
        c_chg=(c("k_m") + 0.5 * (c("k_last") - c("k_m"))) * c("team_carries_fc"),
    )
