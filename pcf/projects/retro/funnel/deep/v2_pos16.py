"""Version 2 (step 2), written before its score. If the shrunk position mix works because eight weeks of a team's mix is a small sample, a longer window should do the same with no constant: the same pie as the base's position mix built on the team's last 16 weeks, less the one built on its last 8."""

import polars as pl

c = pl.col
POS = ["RB", "WR", "TE"]


def _mix(past: pl.DataFrame, g_now: int, weeks: int) -> pl.DataFrame:
    recent = past.filter(c("played") & (c("gw") >= g_now - weeks) & c("pos").is_in(POS))
    tt = recent.group_by("team").agg(tt=c("targets").sum())
    return (
        recent.group_by("team", "pos").agg(tp=c("targets").sum()).join(tt, on="team", how="left")
        .with_columns(m=c("tp") / c("tt").clip(1)).select("team", "pos", "m")
    )


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g_now = int(now["gw"].max())
    r = now.join(_mix(past, g_now, 8).rename({"m": "m8"}), on=["team", "pos"], how="left", maintain_order="left")
    r = r.join(_mix(past, g_now, 16).rename({"m": "m16"}), on=["team", "pos"], how="left", maintain_order="left")
    p = c("p_snap").fill_null(0.5)
    r = r.with_columns(m8=c("m8").fill_null(0.0), m16=c("m16").fill_null(0.0), sh=c("shipped_targets") * p)
    r = r.with_columns(pa=c("sh").sum().over(["team", "game_id", "pos"]).clip(1e-9))
    for k in ("m8", "m16"):
        r = r.with_columns(**{"w" + k: c(k) * c("sh") / c("pa")})
        r = r.with_columns(**{"v" + k: c("w" + k) / c("w" + k).sum().over(["team", "game_id"]).clip(1e-9) * c("team_targets_fc")})
    return r.select("gsis_id", "game_id", t_pos16=c("vm16") - c("vm8"))
