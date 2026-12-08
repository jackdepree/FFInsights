"""What the adapter models' forecasts are scored against, and their pinned backtests
(live-experts round 2, decision 0085). A contract expert brings its own target; a pipeline expert's
outcome is rebuilt here from the same definitions its build scored."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cache

import polars as pl

from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import ros as R
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.dline_play import data as DL
from pcf.experts.dline_play import ladder as DLL
from pcf.experts.line_play import ceo as LPC
from pcf.experts.line_play import data as LP
from pcf.experts.line_play import ladder as LPL
from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as QB
from pcf.experts.vacated_opportunity import data as VD
from pcf.validation.adapters import lines as N

c = pl.col
PO_RUN = "player-opportunity/3eb90c49c3e6446b9cea9af222e5184b/history.parquet"
ROS_RUN = "player-opportunity/ros/07ce31971c704fc7a97c3c75973d0475/history.parquet"
QB_RUN = "qb-talent/talent/cfa68589a8f64f238f565524d81c34f5/history.parquet"
ENV_RUN = "environment/6fd6dfa86d524a9ab5be188c00f513d6/game.parquet"
VAC_RUN = "vacated-live/67156fc95db64f99b3880e5ed70a86cf/history.parquet"
LINE_RUN = "line-play/in_season/bfc3af4e70a144eeb4364f4c3dcb7414/history.parquet"
DLINE_RUN = "dline-play/in_season/e460feda30aa498c99791d5161e335b4/history.parquet"
GAME_RUN = "game-replay/in_season/2e70e599607447828d7b15a142fceaa2/history.parquet"
TEAM = ["game_id", "team"]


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


def vacated(share: str):
    """His share of the team's snaps, targets or carries in the game, if he played (the build
    forecasts the share if he plays)."""

    def truth(gateway: Gateway, seasons: Sequence[int]) -> pl.DataFrame:
        g = _vacated_games(tuple(sorted(seasons)))
        return g.select("gsis_id", "game_id", y=c(share))

    return truth


@cache
def _vacated_games(seasons: tuple[int, ...]) -> pl.DataFrame:
    with VD.at_moment(END_OF_TIME, max(seasons), N.folder("vacated_truth")):
        VD.team_games(refresh=True)
        g = VD.player_games(refresh=True)
    return g.filter(c("season").is_in(list(seasons)))


def finished_seasons(gateway: Gateway, seasons: Sequence[int]) -> list[int]:
    """The seasons with every regular-season game played."""
    games = gateway.view(END_OF_TIME, "in_season", {"team_game": ("schedule", "result")}).table(
        "team_game"
    )
    games = games.filter((c("game_type") == "REG") & c("season").is_in(list(seasons)))
    done = games.group_by("season").agg(left=c("points_for").is_null().sum())
    return done.filter(c("left") == 0)["season"].to_list()


def participation_seasons(seasons: Sequence[int]) -> list[int]:
    """The seasons whose participation (who was pressured) is out: after each season."""
    out = []
    for s in seasons:
        try:
            part = TableSource(seasons=[s]).part("play", "participation")
        except FileNotFoundError:
            continue
        if part.height and part["was_pressure"].drop_nulls().len():
            out.append(s)
    return out


@cache
def _line_frame(seasons: tuple[int, ...], retro_last: int) -> pl.DataFrame:
    with LP.at_moment(END_OF_TIME, max(seasons), N.folder("line_truth"), retro_last=retro_last):
        LPL.features(refresh=True)
        return LPC.columns().filter(c("season").is_in(list(seasons)))


@cache
def _dline_frame(seasons: tuple[int, ...], retro_last: int) -> pl.DataFrame:
    with DL.at_moment(END_OF_TIME, max(seasons), N.folder("dline_truth"), retro_last=retro_last):
        return DLL.features(refresh=True).filter(c("season").is_in(list(seasons)))


def unit(frame, target: str, pressure: bool = False, rest: bool = False):
    """A line's or a front's outcome as the build defines it, per game and offense. `pressure`:
    it needs participation, so only seasons whose participation is out have outcomes. `rest`: over
    the rest of the season, so only finished seasons."""

    def truth(gateway: Gateway, seasons: Sequence[int]) -> pl.DataFrame:
        wanted = sorted(seasons)
        if rest:
            wanted = [s for s in wanted if s in finished_seasons(gateway, wanted)]
        have = participation_seasons(wanted or sorted(seasons))
        if pressure:
            wanted = [s for s in wanted if s in have]
        if not wanted:
            schema = {"game_id": pl.String, "team": pl.String, "y": pl.Float64}
            return pl.DataFrame(schema=schema)
        retro_last = max(wanted) if max(wanted) in have else max(wanted) - 1
        g = frame(tuple(wanted), retro_last)
        return g.select("game_id", "team", y=c(target).cast(pl.Float64)).filter(c("y").is_finite())

    return truth


def points(of: pl.Expr):
    def truth(gateway: Gateway, seasons: Sequence[int]) -> pl.DataFrame:
        g = gateway.view(END_OF_TIME, "in_season", {"game": ("schedule", "result")}).table("game")
        g = g.filter(c("season").is_in(list(seasons))).drop_nulls(["home_score", "away_score"])
        return g.select("game_id", y=of.cast(pl.Float64))

    return truth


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
PIPELINES.update(
    {
        f"vacated-live/{q}": Pipeline(PLAYER, VAC_RUN, q, vacated(share))
        for q, share in (
            ("snap_share", "share"),
            ("target_share", "tgt_share"),
            ("carry_share", "car_share"),
        )
    }
)
PIPELINES.update(
    {
        f"line-play/{q}": Pipeline(TEAM, LINE_RUN, q, unit(_line_frame, target, pressure, rest))
        for q, target, pressure, rest in (
            ("line_pass_next_game", "poe_q", True, False),
            ("line_pass_rest_of_season", "poe_rest_q", True, True),
            ("pressure_next_game", "poe", True, False),
            ("line_run_next_game", "yb_oe", False, False),
            ("line_run_rest_of_season", "yb_rest", False, True),
        )
    }
)
PIPELINES.update(
    {
        f"dline-play/{q}": Pipeline(TEAM, DLINE_RUN, q, unit(_dline_frame, target, pressure, rest))
        for q, target, pressure, rest in (
            ("matchup_pressure_next_game", "pr_oe", True, False),
            ("matchup_pressure_next_game_own", "pr_oe", True, False),
            ("matchup_sack_next_game", "sk_tr", False, False),
            ("matchup_stuff_next_game", "st_t", False, False),
            ("front_pass_next_game", "fpoe", True, False),
            ("front_run_next_game", "fst", False, False),
            ("front_run_rest_of_season", "fst_rest", False, True),
        )
    }
)
PIPELINES.update(
    {
        f"game-replay/{q}": Pipeline(["game_id"], GAME_RUN, q, points(of))
        for q, of in (
            ("home_points", c("home_score")),
            ("away_points", c("away_score")),
            ("home_margin", c("home_score") - c("away_score")),
            ("total_points", c("home_score") + c("away_score")),
        )
    }
)
