"""Position-mix pie: the team's target total split first by its recent position mix (RB, WR, TE), then the e4 shares within each position."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    g_now = now["gw"].max()
    recent = past.filter(c("played") & (c("gw") >= g_now - 8))
    team_tot = recent.group_by("team").agg(tt=c("targets").sum())
    mix = (
        recent.group_by("team", "pos")
        .agg(tp=c("targets").sum())
        .join(team_tot, on="team", how="left")
        .with_columns(mix=c("tp") / c("tt").clip(1))
        .select("team", "pos", "mix")
    )
    r = now.join(mix, on=["team", "pos"], how="left", maintain_order="left").with_columns(
        mix=c("mix").fill_null(0.0),
        sh=c("shipped_targets") * p,
    ).with_columns(
        pos_all=c("sh").sum().over(["team", "game_id", "pos"]),
        t_all=c("sh").sum().over(ALL),
        c_all=(c("shipped_carries") * p).sum().over(ALL),
    ).with_columns(
        w=c("mix") * c("sh") / c("pos_all").clip(1e-9),
    ).with_columns(
        w_all=c("w").sum().over(ALL),
    )  # fmt: skip
    return r.select(
        "gsis_id",
        "game_id",
        t_pie=c("shipped_targets") / c("t_all").clip(1) * c("team_targets_fc"),
        c_pie=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc"),
        t_pos=c("w") / c("w_all").clip(1e-9) * c("team_targets_fc"),
    )
