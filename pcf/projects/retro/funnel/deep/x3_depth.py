"""Explanation test: where he sits in his team's room at his position (rank by usual snap share among teammates who are likely to play), as shipped-forecast times a rank flag, and as shipped times 1 / rank."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    r = now.with_columns(
        eff=c("snap_r8").fill_null(0.0),
        act=(c("p_active").fill_null(0.5) >= 0.5),
    ).with_columns(
        rk=pl.when(c("act")).then(c("eff").rank("ordinal", descending=True).over(["team", "game_id", "pos"])).otherwise(None)
    )
    st, sc = c("shipped_targets"), c("shipped_carries")
    cols = {}
    for k, f in (("d1", c("rk") == 1), ("d2", c("rk") == 2), ("d3", c("rk") >= 3)):
        fl = f.fill_null(False).cast(pl.Float64)
        cols[f"t_{k}"] = st * fl
        cols[f"c_{k}"] = sc * fl
    inv = (1.0 / c("rk")).fill_null(0.0)
    cols["t_dinv"] = st * inv
    cols["c_dinv"] = sc * inv
    return r.select("gsis_id", "game_id", **cols)
