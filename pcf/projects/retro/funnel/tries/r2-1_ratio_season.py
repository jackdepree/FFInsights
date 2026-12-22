"""This season's residual: a team's actual-minus-forecast team total this season, summed and shrunk by four games' worth of zero, applied to its total."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    cur = now.select("season").row(0)[0]
    tg = past.filter(c("season") == cur).group_by("gw", "team", "game_id").agg(
        tt=c("team_targets").first(), tc=c("team_carries").first(),
        ft=c("team_targets_fc").first(), fc=c("team_carries_fc").first(),
    )
    s = tg.group_by("team").agg(
        dt=(c("tt") - c("ft")).sum() / (c("tt").count() + 4),
        dc=(c("tc") - c("fc")).sum() / (c("tc").count() + 4),
    )
    r = now.join(s, on="team", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_seas=c("t_sh_r8").fill_null(0) * c("dt").fill_null(0),
        c_seas=c("c_sh_r8").fill_null(0) * c("dc").fill_null(0),
    )
