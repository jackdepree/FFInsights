"""Explanation test: is it just a nonlinear use of the shipped forecast? Its square, its square root, flags by its size, and a planted null (shipped times a made-up three-way split by a hash of the ids)."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    st, sc = c("shipped_targets").fill_null(0.0), c("shipped_carries").fill_null(0.0)
    h = (c("gsis_id").hash(seed=11) % 3)
    cols = {
        "t_sq": st**2, "c_sq": sc**2,
        "t_rt": st.sqrt(), "c_rt": sc.sqrt(),
        "t_big": st * (st >= 5).cast(pl.Float64), "c_big": sc * (sc >= 8).cast(pl.Float64),
        "t_h0": st * (h == 0).cast(pl.Float64), "c_h0": sc * (h == 0).cast(pl.Float64),
        "t_h1": st * (h == 1).cast(pl.Float64), "c_h1": sc * (h == 1).cast(pl.Float64),
    }
    return now.select("gsis_id", "game_id", **cols)
