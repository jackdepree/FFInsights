"""Given he plays: the base's three pies redone so his own chance of playing is 1 (scoring is on games played) while teammates keep theirs: his share over his own full weight plus teammates' discounted weights."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    r = now.with_columns(
        st=c("shipped_targets") * p,
        sc=c("shipped_carries") * p,
        ca=c("c_sh_r8").fill_null(0.0) * p,
    ).with_columns(
        st_all=c("st").sum().over(ALL),
        sc_all=c("sc").sum().over(ALL),
        ca_all=c("ca").sum().over(ALL),
    )
    t_own, c_own, ca_own = c("shipped_targets"), c("shipped_carries"), c("c_sh_r8").fill_null(0.0)
    return r.select(
        "gsis_id",
        "game_id",
        t_pie_g=t_own / (c("st_all") - c("st") + t_own).clip(1) * c("team_targets_fc"),
        c_pie_g=c_own / (c("sc_all") - c("sc") + c_own).clip(1) * c("team_carries_fc"),
        c_act_g=ca_own / (c("ca_all") - c("ca") + ca_own).clip(1e-9) * c("team_carries_fc"),
    )
