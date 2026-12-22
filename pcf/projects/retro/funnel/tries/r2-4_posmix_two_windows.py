"""Two clocks for the position mix: a team's target mix by position, half from its last 8 games and half from this season to date (last 8 alone where the season has no games yet). Adds the difference from the last-8 mix's split."""

import polars as pl

c = pl.col
WEEKS = 8
POS = ["RB", "WR", "TE"]


def _pie(df: pl.DataFrame, mixcol: str, name: str) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    d = df.with_columns(sh=c("shipped_targets") * p)
    d = d.with_columns(w=c(mixcol) * c("sh") / c("sh").sum().over(["team", "game_id", "pos"]).clip(1e-9))
    return d.with_columns(**{name: c("w") / c("w").sum().over(["team", "game_id"]).clip(1e-9) * c("team_targets_fc")})


def _mix(df: pl.DataFrame, name: str) -> pl.DataFrame:
    tt = df.group_by("team").agg(tt=c("targets").sum())
    return (
        df.group_by("team", "pos")
        .agg(tp=c("targets").sum())
        .join(tt, on="team", how="left")
        .with_columns(**{name: c("tp") / c("tt").clip(1)})
        .select("team", "pos", name)
    )


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g_now = now["gw"].max()
    s = now["season"].max()
    played = past.filter(c("played") & c("pos").is_in(POS))
    last8 = _mix(played.filter(c("gw") >= g_now - WEEKS), "m8")
    season = _mix(played.filter(c("season") == s), "ms")
    r = now.join(last8, on=["team", "pos"], how="left", maintain_order="left")
    r = r.join(season, on=["team", "pos"], how="left", maintain_order="left")
    r = r.with_columns(
        m8=c("m8").fill_null(0.0),
        ms=c("ms").fill_null(c("m8")).fill_null(0.0),
    )
    r = r.with_columns(blend=0.5 * c("m8") + 0.5 * c("ms"))
    r = _pie(r, "blend", "va")
    r = _pie(r, "m8", "vb")
    return r.select("gsis_id", "game_id", t_two_windows=c("va") - c("vb"))
