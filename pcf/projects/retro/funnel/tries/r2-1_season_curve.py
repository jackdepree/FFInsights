"""Season curve: the league's actual-to-forecast ratio for team totals by part of the season, from past weeks, applied to each team's total."""

import polars as pl

c = pl.col


def _bucket(col):
    return pl.when(col <= 4).then(1).when(col <= 9).then(2).when(col <= 14).then(3).otherwise(4)


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    tg = past.group_by("gw", "team", "game_id").agg(
        week=c("week").first(), tt=c("team_targets").first(), tc=c("team_carries").first(),
        ft=c("team_targets_fc").first(), fc=c("team_carries_fc").first(),
    ).with_columns(b=_bucket(c("week")))
    lg = tg.group_by("b").agg(rt=c("tt").sum() / c("ft").sum().clip(1), rc=c("tc").sum() / c("fc").sum().clip(1))
    r = now.with_columns(b=_bucket(c("week"))).join(lg, on="b", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_curve=c("t_sh_r8").fill_null(0) * c("team_targets_fc") * (c("rt").fill_null(1) - 1),
        c_curve=c("c_sh_r8").fill_null(0) * c("team_carries_fc") * (c("rc").fill_null(1) - 1),
    )
