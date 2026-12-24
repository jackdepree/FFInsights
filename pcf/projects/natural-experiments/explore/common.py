# ruff: noqa: E501
"""Natural experiments, stage 1: shared loads. Every read is filtered to 2024 and earlier at the read.

Run scripts from pcf/ with PYTHONPATH=src and PCF_DATA_DIR set.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl

from pcf.core.seal import seal

seal()

from pcf.config import get_config  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
LAST = 2024
SEED = 20261224
MOVE = {"OAK": "LV", "SD": "LAC", "STL": "LA", "WSH": "WAS", "LAR": "LA"}


def zone(name: str) -> Path:
    return get_config().zone(name)


def part(table: str, name: str, first: int, cols: list[str] | None = None) -> pl.DataFrame:
    """A built table part, seasons first..2024, read season folder by season folder."""
    root = zone("tables") / table / name
    frames = []
    for s in range(first, LAST + 1):
        for f in sorted((root / f"season={s}").glob("*.parquet")):
            frames.append(pl.read_parquet(f, columns=cols))
    return pl.concat(frames, how="diagonal_relaxed")


def raw_seasons(dataset: str, first: int, cols: list[str]) -> pl.DataFrame:
    root = zone("raw") / "nflverse" / dataset
    frames = []
    for s in range(first, LAST + 1):
        for f in sorted((root / f"season={s}").glob("*.parquet")):
            frames.append(pl.read_parquet(f, columns=cols))
    return pl.concat(frames, how="diagonal_relaxed")


def team(e: pl.Expr) -> pl.Expr:
    return e.replace(MOVE)


def team_games(first: int = 2006) -> pl.DataFrame:
    """One row per team and regular-season game: k (order in the season), week, date, coach, starter."""
    s = part("team_game", "schedule", first).filter(c("game_type") == "REG")
    p = part("team_game", "pregame", first, ["game_id", "team", "qb_id", "qb_name", "coach"])
    g = s.join(p, on=["game_id", "team"], how="left")
    g = g.with_columns(team=team(c("team")), date=c("kickoff").dt.date()).sort("team", "season", "week")
    g = g.with_columns(k=pl.int_range(pl.len()).over("team", "season"))
    return g.select("game_id", "season", "week", "team", "k", "date", "coach", "qb_id", "qb_name")


def outcomes(tg: pl.DataFrame) -> pl.DataFrame:
    """tg plus off_epa, def_epa, run_epa, pass_oe, ttt per team-game."""
    eff = part("team_game", "efficiency", 2006, ["game_id", "team", "eff_plays", "eff_epa", "eff_run_plays", "eff_run_epa"])
    eff = eff.with_columns(team=team(c("team"))).select("game_id", "team", off_epa=c("eff_epa") / c("eff_plays"), run_epa=c("eff_run_epa") / c("eff_run_plays"))
    out = tg.join(eff, on=["game_id", "team"], how="left")
    pair = tg.select("game_id", "team").join(tg.select("game_id", opp="team"), on="game_id").filter(c("team") != c("opp"))
    d = pair.join(eff.select("game_id", opp="team", def_epa="off_epa"), on=["game_id", "opp"], how="left").select("game_id", "team", "def_epa")
    out = out.join(d, on=["game_id", "team"], how="left")
    pbp = part("play", "pbp", 2006, ["game_id", "play_id", "posteam", "season_type", "pass_oe", "pass_attempt", "sack"]).filter((c("season_type") == "REG") & c("posteam").is_not_null())
    pbp = pbp.with_columns(team=team(c("posteam")), play_id=c("play_id").cast(pl.Int64))
    out = out.join(pbp.group_by("game_id", "team").agg(pass_oe=c("pass_oe").mean()), on=["game_id", "team"], how="left")
    pa = part("play", "participation", 2016, ["game_id", "play_id", "time_to_throw"]).with_columns(play_id=c("play_id").cast(pl.Int64))
    d = pbp.filter((c("pass_attempt") == 1) | (c("sack") == 1)).join(pa, on=["game_id", "play_id"], how="inner").drop_nulls("time_to_throw")
    t = d.group_by("game_id", "team").agg(ttt=c("time_to_throw").mean(), n=pl.len()).filter(c("n") >= 15).drop("n")
    out = out.join(t, on=["game_id", "team"], how="left")
    return out.sort("team", "season", "week")
