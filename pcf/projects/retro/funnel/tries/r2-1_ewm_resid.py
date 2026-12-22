"""Fading miss: a team's actual-minus-forecast team totals over all past games, weighted by recency (half-life three games), shrunk by one game's weight, applied to its total."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    tg = past.group_by("gw", "team", "game_id").agg(
        tt=c("team_targets").first(), tc=c("team_carries").first(),
        ft=c("team_targets_fc").first(), fc=c("team_carries_fc").first(),
    ).with_columns(
        w=(0.5 ** ((c("gw").max().over("team") - c("gw")) / 3.0)),
    ).with_columns(rt=c("tt") - c("ft"), rc=c("tc") - c("fc"))
    s = tg.group_by("team").agg(
        dt=(c("w") * c("rt")).sum() / (c("w").sum() + 1),
        dc=(c("w") * c("rc")).sum() / (c("w").sum() + 1),
    )
    r = now.join(s, on="team", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_ewm=c("t_sh_r8").fill_null(0) * c("dt").fill_null(0),
        c_ewm=c("c_sh_r8").fill_null(0) * c("dc").fill_null(0),
    )
