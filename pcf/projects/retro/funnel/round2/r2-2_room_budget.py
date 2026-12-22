"""Room budget: each team's snap shares at a position are expected to add up to what that room has usually added up to; where this week's room is crowded, every player's snap estimate is scaled down to fit the usual total (and up where it is thin)."""

import polars as pl

c = pl.col


def _out(r: pl.DataFrame) -> pl.DataFrame:
    adj = c("ratio") - 1.0
    return r.select(
        "gsis_id",
        "game_id",
        t_budget=c("shipped_targets").fill_null(0.0) * adj,
        c_budget=c("shipped_carries").fill_null(0.0) * adj,
    )


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played") & c("snap_share").is_not_null())
    room_hist = (
        p.group_by("team", "pos", "game_id")
        .agg(tsum=c("snap_share").sum(), gw=c("gw").first())
        .sort("gw")
        .group_by("team", "pos")
        .agg(hist_sum=c("tsum").tail(8).mean())
    )
    r = now.join(room_hist, on=["team", "pos"], how="left", maintain_order="left")
    sh = c("snap_hat").fill_null(c("snap_r8")).clip(0.05, 1.0)
    exp_room = (c("p_active").fill_null(1.0) * sh).sum().over(["team", "pos", "game_id"])
    f = (c("hist_sum") / exp_room.clip(1e-9)).fill_null(1.0).clip(0.7, 1.4)
    r = r.with_columns(ratio=f)
    return _out(r)
