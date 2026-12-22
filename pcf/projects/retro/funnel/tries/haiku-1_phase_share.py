"""Memory: last season's share early in a season, this season's share once it has games."""

import polars as pl

c = pl.col
K = 4.0  # games of prior weight on last season's share; a fixed prior, not tuned to the score


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = int(now["season"][0])
    played = past.filter(c("played"))
    shares = played.with_columns(
        t_s=c("targets") / c("team_targets").clip(1),
        c_s=c("carries") / c("team_carries").clip(1),
    )
    last = (
        shares.filter(c("season") == season - 1)
        .group_by("gsis_id")
        .agg(t_last=c("t_s").mean(), c_last=c("c_s").mean())
    )
    this = (
        shares.filter(c("season") == season)
        .group_by("gsis_id")
        .agg(
            t_this=c("t_s").mean(),
            c_this=c("c_s").mean(),
            g_this=pl.len(),
        )
    )
    r = now.join(last, on="gsis_id", how="left", maintain_order="left")
    r = r.join(this, on="gsis_id", how="left", maintain_order="left")
    g = c("g_this").fill_null(0)
    w = g / (g + K)
    t_base = c("t_last").fill_null(c("t_sh_r8"))
    c_base = c("c_last").fill_null(c("c_sh_r8"))
    t_s = w * c("t_this").fill_null(0) + (1 - w) * t_base
    c_s = w * c("c_this").fill_null(0) + (1 - w) * c_base
    return r.select(
        "gsis_id", "game_id",
        t_phase=(t_s - c("t_sh_r8")) * c("team_targets_fc"),
        c_phase=(c_s - c("c_sh_r8")) * c("team_carries_fc"),
    )
