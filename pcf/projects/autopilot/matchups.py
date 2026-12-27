# ruff: noqa: E501
"""WAR's weekly units with each side's matchup values: who was expected to rush, block, cover and
catch (the team's previous game's lineup) at their VOE values from the season before, for the unit
and for its opponent.

    PCF_DATA_DIR=<data> PYTHONPATH=src python -X utf8 projects/autopilot/matchups.py"""

import hashlib
import io

import polars as pl

from pcf.config import get_config

c = pl.col
UNITS = "outputs/autopilot/tables/war-units/6c997e7a671336e3/table.parquet"
PLAYS = "outputs/autopilot/tables/plays/9524a1ae5f273a34/table.parquet"
VOE = "outputs/voe/dbad2fdd4a5d4363808b90ba7ce8955f/history.parquet"
JOBS = {"line": "offense", "receiver": "offense", "rush": "defense", "cover": "defense"}
FORECAST = ["uv0", "std", "Pv", "Pg", "P820", "upd"]


def main() -> None:
    root = get_config().zone("outputs").parent
    units = pl.read_parquet(root / UNITS)
    plays = pl.read_parquet(root / PLAYS).filter(c("dropback") == 1)
    voe = pl.read_parquet(root / VOE).with_columns(season=c("season").cast(pl.Int64) + 1)
    games = (
        units.select("game_id", "team", "season", "kickoff")
        .unique(["game_id", "team"])
        .sort("team", "kickoff")
    )
    games = games.with_columns(prev=c("game_id").shift(1).over("team"))
    for job, side in JOBS.items():
        team = "posteam" if side == "offense" else "defteam"
        snaps = plays.select(
            "game_id", team=team, gsis_id=c(f"{side}_players").str.split(";")
        ).explode("gsis_id")
        snaps = snaps.group_by("game_id", "team", "gsis_id").len("n")
        v = voe.filter(c("job") == job).group_by("season", "gsis_id").agg(v=c("value").mean())
        x = games.join(snaps, left_on=["prev", "team"], right_on=["game_id", "team"])
        x = x.join(
            v, on=["season", "gsis_id"], how="inner" if job == "line" else "left"
        ).with_columns(c("v").fill_null(0))
        x = x.group_by("game_id", "team").agg(((c("v") * c("n")).sum() / c("n").sum()).alias(job))
        games = games.join(x, on=["game_id", "team"], how="left")
    opp = (
        games.select("game_id", "team")
        .join(games.select("game_id", opp="team"), on="game_id")
        .filter(c("team") != c("opp"))
    )
    d = units.join(
        games.select("game_id", "team", *JOBS),
        on=["game_id", "team"],
        how="left",
        maintain_order="left",
    )
    d = d.join(opp, on=["game_id", "team"], how="left", maintain_order="left")
    other = games.select("game_id", opp="team", **{f"opp_{j}": c(j) for j in JOBS})
    d = d.join(other, on=["game_id", "opp"], how="left", maintain_order="left")
    theirs = units.select(
        "game_id",
        opp="team",
        side=pl.when(c("side") == "o").then(pl.lit("d")).otherwise(pl.lit("o")),
        **{f"opp_{x}": c(x) for x in FORECAST},
    )
    d = d.join(theirs, on=["game_id", "opp", "side"], how="left", maintain_order="left")
    o = c("side") == "o"
    # the unit's own value and its opponent's in the same matchup: offense blocks and catches, defense rushes and covers
    d = d.with_columns(
        own_front=pl.when(o).then(c("line")).otherwise(c("rush")),
        their_front=pl.when(o).then(c("opp_rush")).otherwise(c("opp_line")),
        own_back=pl.when(o).then(c("receiver")).otherwise(c("cover")),
        their_back=pl.when(o).then(c("opp_cover")).otherwise(c("opp_receiver")),
    ).with_columns(c("own_front", "their_front", "own_back", "their_back").fill_null(0))
    d = d.with_columns(
        front_match=c("own_front") * c("their_front") * 1000,
        back_match=c("own_back") * c("their_back") * 1000,
    )
    d = d.drop_nulls([f"opp_{x}" for x in FORECAST]).sort("game_id", "team", "side")
    buf = io.BytesIO()
    d.write_parquet(buf)
    folder = (
        root
        / "outputs"
        / "autopilot"
        / "tables"
        / "matchup"
        / hashlib.sha1(buf.getvalue()).hexdigest()[:16]
    )
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "table.parquet").write_bytes(buf.getvalue())
    print(folder.relative_to(root).as_posix() + "/table.parquet", d.height, "rows")
    print(d.group_by("side").agg(c("own_front", "their_front", "own_back", "their_back").std()))


if __name__ == "__main__":
    main()
