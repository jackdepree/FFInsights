"""Memory: a sudden role change counts only when his last two games both sit off his long-run level."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    shares = (
        past.filter(c("played"))
        .with_columns(
            t_s=c("targets") / c("team_targets").clip(1),
            c_s=c("carries") / c("team_carries").clip(1),
        )
    )
    long = shares.group_by("gsis_id").agg(
        t_mu=c("t_s").mean(), t_sd=c("t_s").std(),
        c_mu=c("c_s").mean(), c_sd=c("c_s").std(),
        t_last2=c("t_s").tail(2).mean(), c_last2=c("c_s").tail(2).mean(),
        t_min2=c("t_s").tail(2).min(), t_max2=c("t_s").tail(2).max(),
        c_min2=c("c_s").tail(2).min(), c_max2=c("c_s").tail(2).max(),
    )
    r = now.join(long, on="gsis_id", how="left", maintain_order="left")
    # both of the last two games beyond the long-run mean by a full spread, same side
    t_up = (c("t_min2") > c("t_mu") + c("t_sd").fill_null(0))
    t_dn = (c("t_max2") < c("t_mu") - c("t_sd").fill_null(0))
    c_up = (c("c_min2") > c("c_mu") + c("c_sd").fill_null(0))
    c_dn = (c("c_max2") < c("c_mu") - c("c_sd").fill_null(0))
    t_conf = (t_up | t_dn).fill_null(False)
    c_conf = (c_up | c_dn).fill_null(False)
    t_base = pl.when(t_conf).then(c("t_last2")).otherwise(c("t_mu")).fill_null(c("t_sh_r8"))
    c_base = pl.when(c_conf).then(c("c_last2")).otherwise(c("c_mu")).fill_null(c("c_sh_r8"))
    return r.select(
        "gsis_id", "game_id",
        t_confirm=(t_base - c("t_sh_r8")) * c("team_targets_fc"),
        c_confirm=(c_base - c("c_sh_r8")) * c("team_carries_fc"),
    )
