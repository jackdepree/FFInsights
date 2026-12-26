# ruff: noqa: E501
"""Build the caches under interim/voe_new_ideas/ (new files only). The player-week table is the
link grid's (grid_model tables.py plus link_build's pass-play snaps), limited to 2016-2024, with
run stops added. Needs LINK_RULE_DIR."""

from __future__ import annotations

import polars as pl

import common as C

c = pl.col


def players_table() -> pl.DataFrame:
    C.rule_folder()
    import link_build
    import tables

    tables.SEASONS = range(2016, 2025)
    p = tables.plays()
    assert p["season"].min() == 2016 and p["season"].max() == 2024
    players = tables.build_players(p)
    for x in link_build.ceo_counts(p):
        players = players.join(x, on=tables.KEYS, how="left")
    players = players.with_columns(def_db=c("def_db").fill_null(0.0))
    return players.join(run_stops(p), on=tables.KEYS, how="left").with_columns(
        c("run_stop", "run_snap").fill_null(0.0)
    )


def run_stops(p: pl.DataFrame) -> pl.DataFrame:
    """Per player-game: run-play snaps on defense, and tackles on them that left the offense short of
    a successful play (EPA of zero or less), on VOE's run plays."""
    plays, on, _ = C.voe_inputs()
    runs = plays.filter(c("play_type") == "run").select("game_id", "play_id", "epa")
    snaps = (
        on.filter((c("side") == "defense") & (c("play_type") == "run"))
        .group_by("gsis_id", "game_id")
        .agg(run_snap=pl.len().cast(pl.Float64))
    )
    cols = [f"{k}_{i}_player_id" for k, n in (("solo_tackle", 2), ("assist_tackle", 4), ("tackle_with_assist", 2)) for i in range(1, n + 1)]
    q = p.with_columns(c("play_id").cast(pl.Int64)).join(runs.select("game_id", "play_id", short=c("epa") <= 0), on=["game_id", "play_id"])
    tk = (
        pl.concat([q.filter(c("short")).select("game_id", "play_id", gsis_id=c(k)) for k in cols])
        .drop_nulls("gsis_id")
        .unique()
        .join(on.filter(c("side") == "defense").select("game_id", "play_id", "gsis_id"), on=["game_id", "play_id", "gsis_id"], how="semi")
        .group_by("gsis_id", "game_id")
        .agg(run_stop=pl.len().cast(pl.Float64))
    )
    return snaps.join(tk, on=["gsis_id", "game_id"], how="left").with_columns(c("run_stop").fill_null(0.0))


def main() -> None:
    plays, on, info = C.voe_inputs()
    C.write_new(players_table(), "players.parquet")
    C.write_new(C.job_weeks(plays, on, info), "job_weeks.parquet")
    C.write_new(info, "info.parquet")
    C.write_new(C.teams(on), "teams.parquet")
    C.write_new(C.line_fits(plays, on), "line_fits.parquet")
    print("built", C.CACHE)


if __name__ == "__main__":
    main()
