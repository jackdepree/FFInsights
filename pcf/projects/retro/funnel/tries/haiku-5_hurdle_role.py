"""Two counts: how often his last 8 played games were role games (15%+ of team targets or carries), times his share in those games."""

import polars as pl

c = pl.col
CUT = 0.15


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played") & (c("team_targets") > 0) & (c("team_carries") > 0)).with_columns(
        rt=((c("targets") / c("team_targets")) >= CUT).cast(pl.Float64),
        rk=((c("carries") / c("team_carries")) >= CUT).cast(pl.Float64),
        st=c("targets") / c("team_targets"),
        sk=c("carries") / c("team_carries"),
    ).with_columns(
        st_r=c("st") * c("rt"),
        sk_r=c("sk") * c("rk"),
    )
    h = p.group_by("gsis_id").agg(
        t_hit=c("rt").tail(8).mean(),
        t_cond=c("st_r").tail(8).sum() / c("rt").tail(8).sum(),
        k_hit=c("rk").tail(8).mean(),
        k_cond=c("sk_r").tail(8).sum() / c("rk").tail(8).sum(),
    )
    r = now.join(h, on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id",
        "game_id",
        t_hurdle=(c("t_hit") * c("t_cond").fill_null(0)) * c("team_targets_fc"),
        c_hurdle=(c("k_hit") * c("k_cond").fill_null(0)) * c("team_carries_fc"),
    )
