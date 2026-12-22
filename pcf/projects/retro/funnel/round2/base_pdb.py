"""Review: the winners base plus the play discount and room budget."""

import polars as pl

c = pl.col


z0_ALL = ("team", "game_id")


def z0_rank_table(past: pl.DataFrame, season: int) -> pl.DataFrame:
    if season not in z0_TABLE:
        prior = z0_ranked(past.filter(c("season") < season))
        z0_TABLE[season] = prior.group_by(["pos", "rk"]).agg(sh=(c("targets") / c("team_targets")).mean())
    return z0_TABLE[season]


z0_TABLE = {}


def z0_ranked(df: pl.DataFrame) -> pl.DataFrame:
    p = df.filter(c("played") & c("pos").is_in(["RB", "WR", "TE"]) & (c("team_targets") > 0))
    return p.with_columns(rk=c("targets").rank("min", descending=True).over(["game_id", "team"]).clip(1, 6))


def z0_forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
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
    tb = z0_rank_table(past, season)
    rr = (
        z0_ranked(past)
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
        t_all=c("sh_t").sum().over(z0_ALL),
        c_all=(c("shipped_carries") * p).sum().over(z0_ALL),
        sq_all=c("sq").sum().over(z0_ALL),
        g_all=c("gw_").sum().over(z0_ALL),
        ca_all=c("ca").sum().over(z0_ALL),
    ).with_columns(
        w=c("mix") * c("sh_t") / c("pos_all").clip(1e-9),
    ).with_columns(
        w_all=c("w").sum().over(z0_ALL),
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





def z1_forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    return now.select("gsis_id", "game_id", t_pd=c("shipped_targets") * p, c_pd=c("shipped_carries") * p)





def z2_out(r: pl.DataFrame) -> pl.DataFrame:
    adj = c("ratio") - 1.0
    return r.select(
        "gsis_id",
        "game_id",
        t_budget=c("shipped_targets").fill_null(0.0) * adj,
        c_budget=c("shipped_carries").fill_null(0.0) * adj,
    )


def z2_forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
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
    return z2_out(r)


def forecast(past, now):
    r = z0_forecast(past, now)
    r = r.join(z1_forecast(past, now), on=["gsis_id", "game_id"], how="left", maintain_order="left")
    r = r.join(z2_forecast(past, now), on=["gsis_id", "game_id"], how="left", maintain_order="left")
    return r
