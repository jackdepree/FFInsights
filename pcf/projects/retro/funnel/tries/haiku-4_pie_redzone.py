"""Red-zone pie: the team's targets inside the 20 (at the league's red-zone rate) split by each receiver's recent share of his team's red-zone targets, beside the e4 pie."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    tg = past.group_by("team", "game_id").agg(trz=c("rz_targets").sum(), tt=c("team_targets").first())
    rate = tg["trz"].sum() / max(tg["tt"].sum(), 1)
    team_rz = past.join(tg.select("team", "game_id", "trz"), on=["team", "game_id"], how="left").with_columns(
        g=c("rz_targets") / c("trz").clip(1)
    )  # fmt: skip
    gh = team_rz.filter(c("played")).sort("gw").group_by("gsis_id").agg(g_hat=c("g").tail(8).mean())
    r = now.join(gh, on="gsis_id", how="left", maintain_order="left").with_columns(
        w=c("g_hat").fill_null(0.0) * p,
        t_all=(c("shipped_targets") * p).sum().over(ALL),
        c_all=(c("shipped_carries") * p).sum().over(ALL),
    ).with_columns(
        w_all=c("w").sum().over(ALL),
    )  # fmt: skip
    return r.select(
        "gsis_id",
        "game_id",
        t_pie=c("shipped_targets") / c("t_all").clip(1) * c("team_targets_fc"),
        c_pie=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc"),
        t_rz=c("w") / c("w_all").clip(1e-9) * c("team_targets_fc") * rate,
    )
