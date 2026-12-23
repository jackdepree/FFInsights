"""New arrival (v2): a player with no earlier game (hist null, which is how the data marks it) is expected to take the targets and carries his shipped forecast gives him; his team-mates in the same game give that volume up pro rata to their own shipped forecasts."""

import polars as pl

c = pl.col
ROOM = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    nw = now.with_columns(
        a=c("p_active").fill_null(1.0).clip(0.0, 1.0),
        arr=c("hist").is_null().cast(pl.Float64),
        st=c("shipped_targets").fill_null(0.0),
        sc=c("shipped_carries").fill_null(0.0),
    )
    nw = nw.with_columns(
        arr_t=c("st") * c("a") * c("arr"),
        arr_c=c("sc") * c("a") * c("arr"),
        pool_t=c("st") * c("a") * (1 - c("arr")),
        pool_c=c("sc") * c("a") * (1 - c("arr")),
    ).with_columns(
        A_t=c("arr_t").sum().over(ROOM),
        A_c=c("arr_c").sum().over(ROOM),
        P_t=c("pool_t").sum().over(ROOM),
        P_c=c("pool_c").sum().over(ROOM),
    )
    r = nw.with_columns(
        t_newcomer=-(c("A_t") * c("pool_t") / c("P_t").clip(1e-9)),
        c_newcomer=-(c("A_c") * c("pool_c") / c("P_c").clip(1e-9)),
    )
    return r.select("gsis_id", "game_id", "t_newcomer", "c_newcomer")
