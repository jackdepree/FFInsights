"""Memory: a player's recent share, pulled toward his position's average when he has few games."""

import polars as pl

c = pl.col
K = 6.0  # games of weight a position's average carries; a fixed prior, not tuned to the score


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    pos_avg = (
        past.filter(c("played"))
        .group_by("pos")
        .agg(
            t_pos=(c("targets") / c("team_targets").clip(1)).mean(),
            c_pos=(c("carries") / c("team_carries").clip(1)).mean(),
        )
    )
    recent = (
        past.filter(c("played"))
        .group_by("gsis_id")
        .agg(
            pos=c("pos").last(),
            t_own=(c("targets") / c("team_targets").clip(1)).tail(8).mean(),
            c_own=(c("carries") / c("team_carries").clip(1)).tail(8).mean(),
            n=pl.len(),
        )
        .join(pos_avg, on="pos", how="left")
    )
    r = now.join(recent.select("gsis_id", "t_own", "c_own", "n", "t_pos", "c_pos"),
                 on="gsis_id", how="left", maintain_order="left")
    n = c("n").fill_null(0).clip(0, 8)
    w = n / (n + K)
    t_s = w * c("t_own").fill_null(c("t_pos")) + (1 - w) * c("t_pos")
    c_s = w * c("c_own").fill_null(c("c_pos")) + (1 - w) * c("c_pos")
    return r.select(
        "gsis_id", "game_id",
        t_shrink=(t_s - c("t_sh_r8")) * c("team_targets_fc"),
        c_shrink=(c_s - c("c_sh_r8")) * c("team_carries_fc"),
    )
