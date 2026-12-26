# ruff: noqa: E501
"""`qb-talent` in the quarterback's seat of war's weekly forecast (I1258; a candidate, not in the
default run: projects/war/QB_SEAT_RULES.md). The value comes from qb-talent's walk-forward history
(rule e); who it is for is the starter expected before the game (`pcf.experts.qb_starts`)."""

from __future__ import annotations

import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.data.timeline.moments import game_moments
from pcf.experts import qb_starts

c = pl.col
VERSION = 3  # qb-talent's value history
INPUTS = {
    "team_game": ("schedule", "pregame"),
    "player_game": ("roster", "injury", "stats", "depth"),
    "qb-talent/value": VERSION,
}
PG = ("gsis_id", "game_id", "season", "week", "team", "position", "known_at", "on_roster", "report_status",
      "injury_known_at", "attempts", "sacks_suffered", "stats_known_at", "depth", "depth_position")  # fmt: skip


def inputs(first: int, last: int) -> dict[str, pl.DataFrame]:
    """team_game, the quarterbacks' player_game rows, the games' moments and the value rows. The
    tables are read whole and cut at each game's moment by `expected_starters`."""
    gateway = Gateway(TableSource(seasons=range(first - 1, last + 1)))
    view = gateway.view(END_OF_TIME, "retrospective", INPUTS)
    values = view.output("qb-talent/value").filter(
        (c("quantity") == "value_points_game") & (c("season") <= last)
    )
    return {
        "team_game": view.table("team_game"),
        "player_game": view.table("player_game", columns=list(PG)),
        "moments": game_moments(gateway.calendar, "saturday").select("game_id", "moment"),
        "values": values.select("game_id", "team", "season", "gsis_id", "as_of", "mean", "backup"),
    }


def targets(got: dict[str, pl.DataFrame], first: int, last: int) -> pl.DataFrame:
    x = got["team_game"].filter((c("game_type") == "REG") & c("season").is_between(first, last))
    return x.select("game_id", "team", "season", "week").join(got["moments"], on="game_id")


def value_for(expected: pl.DataFrame, values: pl.DataFrame) -> pl.DataFrame:
    """(game_id, team, expected, qb): the expected starter's value. The game's own row when he is
    the listed starter; else his latest row from before the moment; else 0 (a replacement)."""
    own = values.select("game_id", "team", expected="gsis_id", own="mean")
    x = expected.join(own, on=["game_id", "team", "expected"], how="left")
    past = values.select(expected="gsis_id", as_of="as_of", last="mean").sort("as_of")
    x = x.sort("moment").join_asof(
        past, left_on="moment", right_on="as_of", by="expected", strategy="backward",
        allow_exact_matches=False, check_sortedness=False,
    )  # fmt: skip
    return x.select(
        "game_id", "team", "expected", "moment", qb=pl.coalesce("own", "last").fill_null(0.0)
    )


def seats(first: int = 2017, last: int = 2024) -> pl.DataFrame:
    """Per offense's game: the value for the expected starter (`qb`), without the depth chart
    (`qb_nochart`), for the listed starter (`qb_listed`), and the listed and expected ids."""
    got = inputs(first, last)
    t = targets(got, first, last)
    out = None
    for name, chart in (("qb", True), ("qb_nochart", False)):
        e = qb_starts.expected_starters(got["team_game"], got["player_game"], t, chart=chart)
        v = value_for(e, got["values"]).select(
            "game_id", "team", c("qb").alias(name), c("expected").alias(f"{name}_id")
        )
        out = v if out is None else out.join(v, on=["game_id", "team"])
    listed = got["values"].select(
        "game_id", "team", qb_listed="mean", listed_id="gsis_id", backup="backup"
    )
    out = out.join(listed, on=["game_id", "team"], how="left")
    return out.with_columns(c("qb_listed").fill_null(0.0), side=pl.lit("o"))


def add(units: pl.DataFrame, seat: pl.DataFrame, cols: tuple[str, ...] = ("qb",)) -> pl.DataFrame:
    """The seat's columns on war's unit-games: 0 on defense and where there is no value."""
    x = units.join(
        seat.select("game_id", "team", "side", *cols),
        on=["game_id", "team", "side"],
        how="left",
        maintain_order="left",
    )
    return x.with_columns([c(k).fill_null(0.0) for k in cols])
