"""Home and rest for the team total: the league's actual-to-forecast ratio for team totals by home or away and by rest length, from past games."""

import polars as pl

c = pl.col


def _rest(col):
    return pl.when(col <= 5).then(0).when(col <= 7).then(1).otherwise(2)


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    tg = past.group_by("gw", "team", "game_id").agg(
        home=c("home").first(), rest=c("rest").first(),
        tt=c("team_targets").first(), tc=c("team_carries").first(),
        ft=c("team_targets_fc").first(), fc=c("team_carries_fc").first(),
    ).with_columns(k=c("home").cast(pl.Int32) * 3 + _rest(c("rest").fill_null(7)))
    lg = tg.group_by("k").agg(rt=c("tt").sum() / c("ft").sum().clip(1), rc=c("tc").sum() / c("fc").sum().clip(1))
    r = now.with_columns(k=c("home").cast(pl.Int32) * 3 + _rest(c("rest").fill_null(7))).join(
        lg, on="k", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_hr=c("t_sh_r8").fill_null(0) * c("team_targets_fc") * (c("rt").fill_null(1) - 1),
        c_hr=c("c_sh_r8").fill_null(0) * c("team_carries_fc") * (c("rc").fill_null(1) - 1),
    )
