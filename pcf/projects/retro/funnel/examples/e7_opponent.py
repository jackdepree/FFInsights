"""The opponent: targets and carries its last 8 opponents gave to this position, against average."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    games = past.filter(c("played")).group_by("opponent", "pos", "gw").agg(
        t=c("targets").sum(), k=c("carries").sum()
    )
    league = games.filter(c("gw") >= c("gw").max() - 60).group_by("pos").agg(lt=c("t").mean(), lk=c("k").mean())
    allowed = games.sort("gw").group_by("opponent", "pos").agg(t=c("t").tail(8).mean(), k=c("k").tail(8).mean())
    r = now.join(allowed, on=["opponent", "pos"], how="left", maintain_order="left")
    r = r.join(league, on="pos", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_opp=(c("t") / c("lt").clip(0.1) - 1) * c("shipped_targets"),
        c_opp=(c("k") / c("lk").clip(0.1) - 1) * c("shipped_carries"),
    )
