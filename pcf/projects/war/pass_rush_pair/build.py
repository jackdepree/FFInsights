"""The tables of RULES.md, into PCF_DATA_DIR/interim/pass_rush_pair/: man_game (one row per front man,
season and game: pass snaps, hit-or-sack plays, PFR pressures), men (one row per man-season) and
team (season pressure rate). Prints counts only."""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import reader  # noqa: E402

c = pl.col
OUT = reader.DATA / "interim" / "pass_rush_pair"
SEASONS = range(2017, reader.NEW + 1)
IDS = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id"]


def season_tables(s: int) -> tuple[pl.DataFrame, pl.DataFrame]:
    pbp = reader.season_rows(
        "raw/nflverse/pbp", s,
        ["game_id", "play_id", "week", "defteam", "qb_dropback", "qb_kneel", "qb_spike", "two_point_attempt", "sack", *IDS],
    ).with_columns(c("play_id").cast(pl.Int64))  # fmt: skip
    pbp = pbp.filter((c("qb_dropback") == 1) & (c("qb_kneel") == 0) & (c("qb_spike") == 0) & (c("two_point_attempt").fill_null(0) == 0))
    par = reader.season_rows("raw/nflverse/participation", s, ["game_id", "play_id", "was_pressure"], {"nflverse_game_id": "game_id"})
    pbp = pbp.join(par.with_columns(c("play_id").cast(pl.Int64)), on=["game_id", "play_id"], how="left")
    pbp = pbp.with_columns(press=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64)))
    team = pbp.drop_nulls("press").group_by(team="defteam").agg(press=c("press").mean(), dropbacks=pl.len()).with_columns(season=pl.lit(s))

    on = reader.season_rows("tables/player_play/on_field", s, ["game_id", "play_id", "team", "side", "gsis_id", "position"])
    on = on.filter(c("side") == "defense").drop_nulls("gsis_id").with_columns(c("play_id").cast(pl.Int64))
    on = on.join(pbp.select("game_id", "play_id", "week"), on=["game_id", "play_id"])
    cred = pl.concat([pbp.select("game_id", "play_id", gsis_id=k) for k in IDS]).drop_nulls("gsis_id").unique()
    sk = pl.concat([pbp.select("game_id", "play_id", gsis_id=k) for k in IDS[:3]]).drop_nulls("gsis_id").unique()
    on = on.join(cred.with_columns(hs=pl.lit(1)), on=["game_id", "play_id", "gsis_id"], how="left")
    on = on.join(sk.with_columns(sk=pl.lit(1)), on=["game_id", "play_id", "gsis_id"], how="left")
    g = on.group_by("gsis_id", "game_id", "week", "team").agg(
        snaps=pl.len(), hs=c("hs").fill_null(0).sum(), sacks=c("sk").fill_null(0).sum(), position=c("position").mode().sort().first()
    )  # fmt: skip

    pl_ids = pl.read_parquet(reader.DATA / "raw/nflverse/players/players.parquet", columns=["gsis_id", "pfr_id", "weight", "display_name"])
    pl_ids = pl_ids.drop_nulls("gsis_id").unique("gsis_id", keep="first")
    g = g.join(pl_ids, on="gsis_id", how="left").with_columns(season=pl.lit(s))
    if s >= 2018:
        pfr = reader.season_rows("raw/nflverse/pfr_week_def", s, ["game_id", "pfr_player_id", "def_pressures", "def_times_hurried"])
        pfr = pfr.drop_nulls("pfr_player_id").group_by("game_id", pfr_id="pfr_player_id").agg(pfr=c("def_pressures").sum(), hurries=c("def_times_hurried").sum())
        g = g.join(pfr, on=["game_id", "pfr_id"], how="left")
        # a man with a PFR id and no row had no pressure that game
        g = g.with_columns(c("pfr", "hurries").fill_null(0).cast(pl.Float64))
        g = g.with_columns(pl.when(c("pfr_id").is_null()).then(None).otherwise(c("pfr")).alias("pfr"))
    else:
        g = g.with_columns(pfr=pl.lit(None, pl.Float64), hurries=pl.lit(None, pl.Float64))
    return g, team


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    games, teams = [], []
    for s in SEASONS:
        g, t = season_tables(s)
        games.append(g)
        teams.append(t)
        print("read", s, g.height, flush=True)
    g = pl.concat(games, how="diagonal_relaxed")
    g.write_parquet(OUT / f"man_game_{reader.NEW}.parquet")
    pl.concat(teams).write_parquet(OUT / f"team_{reader.NEW}.parquet")
    men = g.group_by("gsis_id", "season").agg(
        name=c("display_name").first(), weight=c("weight").first(), position=c("position").mode().sort().first(),
        team=c("team").sort_by("snaps").last(), snaps=c("snaps").sum(), games=pl.len(), hs=c("hs").sum(), sacks=c("sacks").sum(),
        pfr=c("pfr").sum(), hurries=c("hurries").sum(), has_pfr=c("pfr").is_not_null().all(), week_max=c("week").max(),
    )  # fmt: skip
    # the team where he played the most snaps, not the single biggest game
    main_team = g.group_by("gsis_id", "season", "team").agg(n=c("snaps").sum()).sort("n", "team").group_by("gsis_id", "season").agg(team=c("team").last())
    men = men.drop("team").join(main_team, on=["gsis_id", "season"])
    group = (
        pl.when(c("position").is_in(["DT", "NT"]) | ((c("position") == "DE") & (c("weight") >= 280))).then(pl.lit("interior"))
        .when((c("position") == "DE") | ((c("position") == "OLB") & (c("weight") >= 240))).then(pl.lit("edge"))
    )  # fmt: skip
    men = men.with_columns(grp=group, pfr=pl.when(c("has_pfr") & (c("season") >= 2018)).then(c("pfr"))).drop_nulls("grp")
    men.write_parquet(OUT / f"men_{reader.NEW}.parquet")
    print(men.filter(c("snaps") >= 150).group_by("season", "grp").len().sort("season", "grp").to_pandas() if False else men.filter(c("snaps") >= 150).group_by("season", "grp").len().sort("season", "grp").to_dicts())


if __name__ == "__main__":
    main()
