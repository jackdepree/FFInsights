"""Per-snap rate: his last 12 games' targets and carries per snap, times forecast snaps (his share of the team's expected snaps)."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played") & (c("offense_snaps") > 0))
    rate = p.group_by("gsis_id").agg(
        t=(c("targets").tail(12).sum() / c("offense_snaps").tail(12).sum()),
        k=(c("carries").tail(12).sum() / c("offense_snaps").tail(12).sum()),
    )
    ts = p.group_by("team", "gw").agg(s=c("team_snaps").first()).sort("gw").group_by("team").agg(s=c("s").tail(8).mean())
    r = now.join(rate, on="gsis_id", how="left", maintain_order="left").join(ts, on="team", how="left", maintain_order="left")
    n = c("snap_hat").fill_null(c("snap_r8")) * c("s")
    return r.select(
        "gsis_id", "game_id",
        t_rate=(c("t") * n - c("shipped_targets")).fill_null(0),
        c_rate=(c("k") * n - c("shipped_carries")).fill_null(0),
    )
