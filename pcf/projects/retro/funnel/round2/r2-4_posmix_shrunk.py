"""Position mix pulled toward the league: a team's last-8 target mix by position, shrunk to the league's mix with 4 pseudo-games. Adds the difference its split makes from the raw mix's split."""

import polars as pl

c = pl.col
WEEKS = 8
K = 4.0  # pseudo-games of league mix, set before scoring
POS = ["RB", "WR", "TE"]


def _pie(df: pl.DataFrame, mixcol: str, name: str) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    d = df.with_columns(sh=c("shipped_targets") * p)
    d = d.with_columns(w=c(mixcol) * c("sh") / c("sh").sum().over(["team", "game_id", "pos"]).clip(1e-9))
    return d.with_columns(**{name: c("w") / c("w").sum().over(["team", "game_id"]).clip(1e-9) * c("team_targets_fc")})


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g_now = now["gw"].max()
    recent = past.filter(c("played") & (c("gw") >= g_now - WEEKS) & c("pos").is_in(POS))
    tt = recent.group_by("team").agg(tt=c("targets").sum(), ng=c("game_id").n_unique())
    raw = (
        recent.group_by("team", "pos")
        .agg(tp=c("targets").sum())
        .join(tt, on="team", how="left")
        .with_columns(raw=c("tp") / c("tt").clip(1))
        .select("team", "pos", "raw", "ng")
    )
    lg = (
        recent.group_by("pos")
        .agg(lp=c("targets").sum())
        .with_columns(lmix=c("lp") / c("lp").sum())
        .select("pos", "lmix")
    )
    grid = tt.select("team", "ng").join(lg, how="cross").join(raw.select("team", "pos", "raw"), on=["team", "pos"], how="left")
    grid = grid.with_columns(
        raw=c("raw").fill_null(0.0),
        mix_s=(c("ng") * c("raw").fill_null(0.0) + K * c("lmix")) / (c("ng") + K),
    ).select("team", "pos", "raw", "mix_s")
    r = now.join(grid, on=["team", "pos"], how="left", maintain_order="left")
    r = r.with_columns(
        raw=c("raw").fill_null(0.0),
        mix_s=c("mix_s").fill_null(0.0),
    )
    r = _pie(r, "mix_s", "va")
    r = _pie(r, "raw", "vb")
    return r.select("gsis_id", "game_id", t_shr_mix=c("va") - c("vb"))
