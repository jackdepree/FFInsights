"""Snap mix for targets: a team's last-8 offensive snaps by position (backs, receivers, tight ends) set the position split of its targets, in place of its last-8 target mix. Adds the difference from the target mix's split."""

import polars as pl

c = pl.col
WEEKS = 8
POS = ["RB", "WR", "TE"]


def _pie(df: pl.DataFrame, mixcol: str, name: str) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    d = df.with_columns(sh=c("shipped_targets") * p)
    d = d.with_columns(w=c(mixcol) * c("sh") / c("sh").sum().over(["team", "game_id", "pos"]).clip(1e-9))
    return d.with_columns(**{name: c("w") / c("w").sum().over(["team", "game_id"]).clip(1e-9) * c("team_targets_fc")})


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g_now = now["gw"].max()
    recent = past.filter(c("played") & (c("gw") >= g_now - WEEKS) & c("pos").is_in(POS))
    tt = recent.group_by("team").agg(tt=c("targets").sum(), ts=c("offense_snaps").sum())
    tp = recent.group_by("team", "pos").agg(tp=c("targets").sum(), sp=c("offense_snaps").sum())
    mix = (
        tp.join(tt, on="team", how="left")
        .with_columns(
            raw=c("tp") / c("tt").clip(1),
            snap=c("sp") / c("ts").clip(1),
        )
        .select("team", "pos", "raw", "snap")
    )
    r = now.join(mix, on=["team", "pos"], how="left", maintain_order="left")
    r = r.with_columns(raw=c("raw").fill_null(0.0), snap=c("snap").fill_null(0.0))
    r = _pie(r, "snap", "va")
    r = _pie(r, "raw", "vb")
    return r.select("gsis_id", "game_id", t_snap_mix=c("va") - c("vb"))
