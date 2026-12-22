"""Pie among the active: the team total re-split among the teammates likely to play, by each one's recent share of the team's targets and carries."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    hist = (
        past.filter(c("played"))
        .sort("gw")
        .group_by("gsis_id")
        .agg(
            t_rel=(c("targets") / c("team_targets").clip(1)).tail(6).mean(),
            c_rel=(c("carries") / c("team_carries").clip(1)).tail(6).mean(),
        )
    )
    r = now.join(hist, on="gsis_id", how="left", maintain_order="left").with_columns(
        t_rel=c("t_rel").fill_null(c("t_sh_r8")).fill_null(0.0),
        c_rel=c("c_rel").fill_null(c("c_sh_r8")).fill_null(0.0),
        a=c("p_active").fill_null(0.5),
    ).with_columns(
        tw=c("t_rel") * c("a"),
        cw=c("c_rel") * c("a"),
    ).with_columns(
        t_all=(c("shipped_targets") * p).sum().over(ALL),
        c_all=(c("shipped_carries") * p).sum().over(ALL),
        tw_all=c("tw").sum().over(ALL),
        cw_all=c("cw").sum().over(ALL),
    )  # fmt: skip
    return r.select(
        "gsis_id",
        "game_id",
        t_pie=c("shipped_targets") / c("t_all").clip(1) * c("team_targets_fc"),
        c_pie=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc"),
        t_act=c("tw") / c("tw_all").clip(1e-9) * c("team_targets_fc"),
        c_act=c("cw") / c("cw_all").clip(1e-9) * c("team_carries_fc"),
    )
