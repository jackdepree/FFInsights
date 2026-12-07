"""What the adapter models' forecasts are scored against, and their pinned backtests
(live-experts round 2, decision 0085). A contract expert brings its own target; a pipeline expert's
outcome is rebuilt here from the same definitions its build scored."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import polars as pl

from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import ros as R
from pcf.data.gateway import END_OF_TIME, Gateway
from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as QB

c = pl.col
PO_RUN = "player-opportunity/3eb90c49c3e6446b9cea9af222e5184b/history.parquet"
ROS_RUN = "player-opportunity/ros/07ce31971c704fc7a97c3c75973d0475/history.parquet"
QB_RUN = "qb-talent/talent/cfa68589a8f64f238f565524d81c34f5/history.parquet"
ENV_RUN = "environment/6fd6dfa86d524a9ab5be188c00f513d6/game.parquet"


@dataclass(frozen=True)
class Pipeline:
    keys: list[str]
    history: str  # under the outputs zone
    quantity: str
    truth: Callable[[Gateway, Sequence[int]], pl.DataFrame]  # keys + y
    kind: str = "amount"


def _games(seasons: Sequence[int]) -> pl.DataFrame:
    """Rostered rows of played games: gsis_id, game_id, season, team, targets, carries, opps."""
    out = []
    for s in seasons:
        pg, tg = F._one_season(s)
        played = tg.filter(c("team_targets").is_not_null()).select("game_id", "team")
        out.append(
            pg.join(played, on=["game_id", "team"], how="semi").select(
                "gsis_id",
                "game_id",
                "season",
                "week",
                "team",
                "targets",
                "carries",
                opps=c("targets") + c("carries"),
            )
        )
    return pl.concat(out)


def next_game(target: str):
    def truth(gateway: Gateway, seasons: Sequence[int]) -> pl.DataFrame:
        return _games(seasons).select("gsis_id", "game_id", y=c(target).cast(pl.Float64))

    return truth


def rest_of_season(target: str):
    """Per team game left, this one included, for rows with enough games left (the build's
    `ros_ok`). A season still being played has no outcome yet."""

    def truth(gateway: Gateway, seasons: Sequence[int]) -> pl.DataFrame:
        games = gateway.view(END_OF_TIME, "in_season", {"team_game": ("schedule", "result")}).table(
            "team_game"
        )
        games = games.filter((c("game_type") == "REG") & c("season").is_in(list(seasons)))
        done = games.group_by("season").agg(left=c("points_for").is_null().sum())
        seasons = done.filter(c("left") == 0)["season"].to_list()
        empty = pl.DataFrame(schema={"gsis_id": pl.String, "game_id": pl.String, "y": pl.Float64})
        if not seasons:
            return empty
        left = games.sort("team", "season", "kickoff").select(
            "game_id", "team", n_rem=pl.int_range(pl.len(), 0, -1).over("team", "season")
        )
        d = _games(seasons).join(left, on=["game_id", "team"], how="left")
        d = d.sort("gsis_id", "season", "week")
        total = c(target).reverse().cum_sum().reverse().over("gsis_id", "season")
        d = d.with_columns(y=total / c("n_rem"))
        return d.filter(c("n_rem") >= R.MIN_LEFT).select("gsis_id", "game_id", "y")

    return truth


def qb_next(gateway: Gateway, seasons: Sequence[int]) -> pl.DataFrame:
    """His EPA a dropback over the situation, games with 15+ dropbacks (the build's floor)."""
    out = []
    for s in seasons:
        d, _, _ = QB._season_plays(s)
        g = d.group_by("game_id", gsis_id="id").agg(db=c("db").sum(), e=c("epa_x").sum())
        out.append(
            g.filter(c("db") >= K.GAME_FLOOR).select("game_id", "gsis_id", y=c("e") / c("db"))
        )
    return pl.concat(out)


def game_total(gateway: Gateway, seasons: Sequence[int]) -> pl.DataFrame:
    g = gateway.view(END_OF_TIME, "in_season", {"game": ("schedule", "result")}).table("game")
    g = g.filter(c("season").is_in(list(seasons))).drop_nulls(["home_score", "away_score"])
    return g.select("game_id", y=(c("home_score") + c("away_score")).cast(pl.Float64))


PLAYER = ["gsis_id", "game_id"]
PIPELINES: dict[str, Pipeline] = {
    **{
        f"player-opportunity/{t}": Pipeline(PLAYER, PO_RUN, t, next_game(t))
        for t in ("targets", "carries", "opps")
    },
    **{
        f"player-opportunity/ros_{t}": Pipeline(PLAYER, ROS_RUN, f"ros_{t}", rest_of_season(t))
        for t in ("targets", "carries", "opps")
    },
    "qb-talent/next_game": Pipeline(
        ["game_id", "gsis_id"], QB_RUN, "next_game_epa_per_dropback", qb_next
    ),
}
PIPELINES["environment/total"] = Pipeline(["game_id"], ENV_RUN, "total", game_total)
# qb-talent/value has no outcome to score: points over a backup who didn't play.
