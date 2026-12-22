"""The winners' base (round two): the plain team pie, the carry split among those likely to play, position-mix pie, goal-line carries, sharp pie, per-snap rates and rank share, frozen as one set of columns."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def _rank_table(past: pl.DataFrame, season: int) -> pl.DataFrame:
    if season not in _TABLE:
        prior = _ranked(past.filter(c("season") < season))
        _TABLE[season] = prior.group_by(["pos", "rk"]).agg(sh=(c("targets") / c("team_targets")).mean())
    return _TABLE[season]


_TABLE = {}


def _ranked(df: pl.DataFrame) -> pl.DataFrame:
    p = df.filter(c("played") & c("pos").is_in(["RB", "WR", "TE"]) & (c("team_targets") > 0))
    return p.with_columns(rk=c("targets").rank("min", descending=True).over(["game_id", "team"]).clip(1, 6))


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)

    # --- history-based pieces -------------------------------------------------------------
    # goal-line share (pie_goalline)
    team_gl = past.group_by("team", "game_id").agg(tgl=c("gl_carries").sum())
    gl = (
        past.filter(c("played"))
        .join(team_gl, on=["team", "game_id"], how="left")
        .with_columns(g=c("gl_carries") / c("tgl").clip(1))
        .sort("gw")
        .group_by("gsis_id")
        .agg(g_hat=c("g").tail(8).mean())
    )
    # position mix over the team's last 8 weeks (pie_posmix)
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
    # per snap rates (per_snap)
    rate = (
        past.filter(c("played") & (c("offense_snaps") > 0) & (c("team_snaps") > 0))
        .group_by("gsis_id")
        .agg(
            t_ps=(c("targets") / c("offense_snaps")).tail(8).mean(),
            k_ps=(c("carries") / c("offense_snaps")).tail(8).mean(),
            plays=c("team_snaps").tail(8).mean(),
        )
    )
    # rank share (rank_share)
    season = int(now["season"][0])
    tb = _rank_table(past, season)
    rr = (
        _ranked(past)
        .join(tb, on=["pos", "rk"], how="left")
        .group_by("gsis_id")
        .agg(sh_rank=c("sh").tail(8).mean())
    )

    r = (
        now.join(gl, on="gsis_id", how="left", maintain_order="left")
        .join(mix, on=["team", "pos"], how="left", maintain_order="left")
        .join(rate, on="gsis_id", how="left", maintain_order="left")
        .join(rr, on="gsis_id", how="left", maintain_order="left")
    )
    r = r.with_columns(
        mix=c("mix").fill_null(0.0),
        g_hat=c("g_hat").fill_null(0.0),
        sh_t=c("shipped_targets") * p,
        sq=(c("t_sh_r8").fill_null(0.0) * p) ** 2,
        gw_=c("g_hat") * p,
        ca=c("c_sh_r8").fill_null(0.0) * p,
    ).with_columns(
        pos_all=c("sh_t").sum().over(["team", "game_id", "pos"]),
        t_all=c("sh_t").sum().over(ALL),
        c_all=(c("shipped_carries") * p).sum().over(ALL),
        sq_all=c("sq").sum().over(ALL),
        g_all=c("gw_").sum().over(ALL),
        ca_all=c("ca").sum().over(ALL),
    ).with_columns(
        w=c("mix") * c("sh_t") / c("pos_all").clip(1e-9),
    ).with_columns(
        w_all=c("w").sum().over(ALL),
    )  # fmt: skip
    snaps = c("snap_hat").fill_null(c("snap_r8")) * c("plays")
    return r.select(
        "gsis_id",
        "game_id",
        t_pie=c("shipped_targets") / c("t_all").clip(1) * c("team_targets_fc"),
        c_pie=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc"),
        c_act=c("ca") / c("ca_all").clip(1e-9) * c("team_carries_fc"),
        t_pos=c("w") / c("w_all").clip(1e-9) * c("team_targets_fc"),
        c_gl=c("gw_") / c("g_all").clip(1) * c("team_carries_fc"),
        t_sharp=c("sq") / c("sq_all").clip(1e-9) * c("team_targets_fc"),
        t_ps=c("t_ps") * snaps,
        c_ps=c("k_ps") * snaps,
        t_rank=c("sh_rank") * c("team_targets_fc"),
    )
