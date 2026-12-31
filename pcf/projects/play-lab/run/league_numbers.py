"""Real numbers for experiment C's lab league, 2021-2024 regular seasons. Run: PCF_DATA_DIR=<pcf/data> python league_numbers.py

Writes league_numbers.json: runs per team, how often a season's starters miss games and leave the field, how the
runs split between a team's backs, and how often players change teams or drop out. 2025 is never read.
"""

from __future__ import annotations

import json
from pathlib import Path

import polars as pl

from make_gains import SEASONS, read
import os

OUT = Path(__file__).with_name("league_numbers.json")
TOP = dict(OL=5, DL=4, RB=3)
REGULAR = dict.fromkeys(("OL",), 100) | dict(DL=100, RB=100)


def season(s: int) -> tuple[pl.DataFrame, pl.DataFrame]:
    """One row a player on the field on a run; one row a run."""
    raw = Path(os.environ["PCF_DATA_DIR"]) / "raw" / "nflverse"
    pbp = read(raw, "pbp", s, ["game_id", "play_id", "season_type", "rush_attempt", "qb_kneel", "qb_scramble",
                               "two_point_attempt", "posteam", "defteam", "rusher_player_id"]).filter(
        (pl.col("season_type") == "REG") & (pl.col("rush_attempt") == 1) & (pl.col("qb_kneel") == 0)
        & (pl.col("qb_scramble") == 0) & (pl.col("two_point_attempt") == 0)
    ).with_columns(pl.col("play_id").cast(pl.Int64))
    part = read(raw, "participation", s, ["nflverse_game_id", "play_id", "offense_players", "defense_players"]).rename(
        {"nflverse_game_id": "game_id"}).with_columns(pl.col("play_id").cast(pl.Int64))
    runs = pbp.join(part, on=["game_id", "play_id"], how="inner", validate="1:1")
    pos = read(raw, "weekly_rosters", s, ["gsis_id", "position"]).drop_nulls().group_by("gsis_id").agg(
        pl.col("position").mode().sort().first()).with_columns(
        group=pl.col("position").replace({"FB": "RB"}))
    on = pl.concat([
        runs.select("game_id", "play_id", team=team, gsis_id=pl.col(col).str.split(";")).explode("gsis_id")
        for team, col in (("posteam", "offense_players"), ("defteam", "defense_players"))
    ]).join(pos.select("gsis_id", "group"), on="gsis_id").filter(pl.col("group").is_in(list(TOP)))
    return on.with_columns(season=pl.lit(s)), runs.with_columns(season=pl.lit(s)).join(
        pos.select(rusher_player_id="gsis_id", group="group"), on="rusher_player_id", how="left")


def main() -> None:
    both = [season(s) for s in SEASONS]
    on = pl.concat([b[0] for b in both])
    runs = pl.concat([b[1] for b in both])
    per_team = runs.group_by("season", "posteam").len()
    out: dict = dict(seasons=list(SEASONS), runs_per_team=float(per_team["len"].mean()),
                     games=float(runs.group_by("season", "posteam").agg(pl.col("game_id").n_unique())["game_id"].mean()))

    snaps = on.group_by("season", "team", "group", "gsis_id").len()
    games = on.group_by("season", "team", "group", "game_id").agg(plays=pl.col("play_id").n_unique())
    teamplays = pl.concat([runs.select("season", "game_id", "play_id", team=pl.col(k)) for k in ("posteam", "defteam")])
    # offense's runs for OL and RB, the runs faced for DL
    faced = pl.concat([
        runs.group_by("season", "game_id", team=pl.col("posteam")).len().join(pl.DataFrame({"group": ["OL", "RB"]}), how="cross"),
        runs.group_by("season", "game_id", team=pl.col("defteam")).len().with_columns(group=pl.lit("DL")).select(
            "season", "game_id", "team", "len", "group"),
    ])
    del teamplays, games
    for group, n in TOP.items():
        top = (snaps.filter(pl.col("group") == group).sort(["len", "gsis_id"], descending=[True, False])
               .group_by("season", "team", maintain_order=True).head(1 if group == "RB" else n))
        team_games = faced.filter(pl.col("group") == group).join(top.select("season", "team", "gsis_id"), on=["season", "team"])
        played = on.filter(pl.col("group") == group).group_by("season", "team", "game_id", "gsis_id").agg(on=pl.len())
        g = team_games.join(played, on=["season", "team", "game_id", "gsis_id"], how="left").with_columns(pl.col("on").fill_null(0))
        there = g.filter(pl.col("on") > 0)
        out[f"{group}_game_missed"] = float((g["on"] == 0).mean())
        out[f"{group}_off_field"] = float(1 - there["on"].sum() / there["len"].sum())

    carries = runs.filter(pl.col("group") == "RB").group_by("season", "posteam", "rusher_player_id").len()
    shares = (carries.sort("len", descending=True).with_columns(
        rank=pl.int_range(pl.len()).over("season", "posteam"), share=pl.col("len") / pl.col("len").sum().over("season", "posteam"))
        .filter(pl.col("rank") < 3).group_by("rank").agg(pl.col("share").mean()).sort("rank"))
    raw3 = shares["share"].to_list()
    out["back_shares"] = [v / sum(raw3) for v in raw3]
    out["back_shares_raw"] = raw3

    main_team = (snaps.sort("len", descending=True).group_by("season", "gsis_id", "group", maintain_order=True)
                 .first().filter(pl.col("len") >= 100))
    nxt = (snaps.sort("len", descending=True).group_by("season", "gsis_id", maintain_order=True).first()
           .select(pl.col("season") - 1, "gsis_id", next="team"))
    pairs = main_team.filter(pl.col("season") < max(SEASONS)).join(nxt, on=["season", "gsis_id"], how="left")
    for group in TOP:
        p = pairs.filter(pl.col("group") == group)
        stay = p.filter(pl.col("next").is_not_null())
        out[f"{group}_gone"] = float(p["next"].is_null().mean())
        out[f"{group}_moved"] = float((stay["next"] != stay["team"]).mean())
        out[f"{group}_pairs"] = p.height
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
