"""Offense and defense rated apart, from games finished before the week only
(MEASURES2.md, fix 4)."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.composites.game_simulator.measures import epa_home
from pcf.composites.game_simulator.records import PASS, PEN, RUN

c = pl.col
LAST_WEIGHT = 0.4  # last season's games against this season's
SHRINK = 8  # games of an average team added to every rating


def team_games(records: pl.DataFrame, games: pl.DataFrame, ep: np.ndarray) -> pl.DataFrame:
    """One row a team a game: its mean points-value a run, pass or penalty, and the same allowed."""
    v = epa_home(records, ep) * (1 - 2 * records["off"].to_numpy().astype(np.int64))
    p = records.with_columns(v=pl.Series(v)).filter(c("kind").is_in([RUN, PASS, PEN]))
    a = p.group_by("game_id", "off").agg(v=c("v").mean())
    g = games.select("game_id", "season", "week", "home_team", "away_team")
    out = []
    for side, team in ((0, "home_team"), (1, "away_team")):
        out.append(
            g.join(a.filter(c("off") == side).select("game_id", offv=c("v")), on="game_id")
            .join(a.filter(c("off") == 1 - side).select("game_id", defv=c("v")), on="game_id")
            .select("game_id", "season", "week", "offv", "defv", team=c(team))
        )
    return pl.concat(out)


def rating(table: pl.DataFrame, season: int, team: str, week: int) -> tuple[float, float]:
    """A team's offense and defense against average before `week`, from this season's earlier
    games and last season's (weighted less), pulled toward average."""
    mean = table.filter(c("season") == season - 1)["offv"].mean()
    a = table.filter(c("season") == season, c("team") == team, c("week") < week)
    b = table.filter(c("season") == season - 1, c("team") == team)
    w = a.height + LAST_WEIGHT * b.height + SHRINK
    off, dfn = (
        float(((a[k] - mean).sum() + LAST_WEIGHT * (b[k] - mean).sum()) / w)
        for k in ("offv", "defv")
    )
    return off, dfn


def surplus(table: pl.DataFrame, games: pl.DataFrame, season: int) -> np.ndarray:
    """(games, 2), in the order of the season's games by id: each side's expected points-value a
    snap above average. `table` is `team_games` for this season and the one before."""
    rows = games.filter(c("season") == season).sort("game_id")
    seen: dict[tuple[str, int], tuple[float, float]] = {}

    def of(team: str, week: int) -> tuple[float, float]:
        if (team, week) not in seen:
            seen[team, week] = rating(table, season, team, week)
        return seen[team, week]

    out = np.zeros((rows.height, 2))
    for i, r in enumerate(rows.iter_rows(named=True)):
        ho, hd = of(r["home_team"], r["week"])
        ao, ad = of(r["away_team"], r["week"])
        out[i] = ho + ad, ao + hd
    return out
