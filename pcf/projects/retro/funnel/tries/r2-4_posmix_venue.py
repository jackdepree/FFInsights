"""Venue mix: a team's target mix by position in its last 16 games at the same venue (home or away as in the forecast game), shrunk to its last-8 mix with 4 pseudo-games. Adds the difference from the last-8 mix's split."""

import polars as pl

c = pl.col
WEEKS = 8
VENUE_WEEKS = 16
K = 4.0  # pseudo-games of the last-8 mix, set before scoring
POS = ["RB", "WR", "TE"]


def _pie(df: pl.DataFrame, mixcol: str, name: str) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    d = df.with_columns(sh=c("shipped_targets") * p)
    d = d.with_columns(w=c(mixcol) * c("sh") / c("sh").sum().over(["team", "game_id", "pos"]).clip(1e-9))
    return d.with_columns(**{name: c("w") / c("w").sum().over(["team", "game_id"]).clip(1e-9) * c("team_targets_fc")})


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g_now = now["gw"].max()
    played = past.filter(c("played") & c("pos").is_in(POS))
    r8 = played.filter(c("gw") >= g_now - WEEKS)
    tt8 = r8.group_by("team").agg(tt=c("targets").sum())
    m8 = (
        r8.group_by("team", "pos")
        .agg(tp=c("targets").sum())
        .join(tt8, on="team", how="left")
        .with_columns(m8=c("tp") / c("tt").clip(1))
        .select("team", "pos", "m8")
    )
    rv = played.filter(c("gw") >= g_now - VENUE_WEEKS)
    tv = rv.group_by("team", "home").agg(tv=c("targets").sum(), ng=c("game_id").n_unique())
    mv = (
        rv.group_by("team", "home", "pos")
        .agg(tp=c("targets").sum())
        .join(tv, on=["team", "home"], how="left")
        .with_columns(mv=c("tp") / c("tv").clip(1))
        .select("team", "home", "pos", "mv", "ng")
    )
    r = now.join(m8, on=["team", "pos"], how="left", maintain_order="left")
    r = r.with_columns(m8=c("m8").fill_null(0.0))
    r = r.join(mv, on=["team", "home", "pos"], how="left", maintain_order="left")
    r = r.with_columns(
        mv=c("mv").fill_null(0.0),
        ng=c("ng").fill_null(0.0),
    ).with_columns(
        blend=(c("ng") * c("mv") + K * c("m8")) / (c("ng") + K),
    )
    r = _pie(r, "blend", "va")
    r = _pie(r, "m8", "vb")
    return r.select("gsis_id", "game_id", t_venue_mix=c("va") - c("vb"))
