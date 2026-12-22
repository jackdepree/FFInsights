"""All three together: targets rank in the room (top two by share x chance active), the carries slack, and the carries rank of the backs."""

import polars as pl

c = pl.col
T = ("team", "game_id")
R = ("team", "game_id", "pos")


def forecast(past, now):
    a = c("p_active").fill_null(1.0)
    q = past.filter(c("gw") >= c("gw").max() - 60).with_columns(ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T))
    k0 = q["ks"].mean() if q.height else 0.9
    isrb = (c("pos") == "RB").cast(pl.Float64)
    r = now.with_columns(
        ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T),
        rc=(c("c_sh_r8").fill_null(0) * isrb).rank("ordinal", descending=True).over(T),
        rt=(c("t_sh_r8").fill_null(0) * a).rank("ordinal", descending=True).over(R),
    )
    fc = c("team_carries_fc") * isrb
    ft = c("team_targets_fc")
    return r.select(
        "gsis_id", "game_id",
        t_top=(c("rt") == 1).cast(pl.Float64) * ft, t_sec=(c("rt") == 2).cast(pl.Float64) * ft,
        c_slack=(k0 - c("ks")) * c("shipped_carries").fill_null(0) * isrb,
        c_top=(c("rc") == 1).cast(pl.Float64) * fc, c_sec=(c("rc") == 2).cast(pl.Float64) * fc,
    )
