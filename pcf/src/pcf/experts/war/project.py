# ruff: noqa: E501
"""war's weekly projections: for each unit and game, the expected lineup's ratings from completed
seasons, weighted by each player's share of the unit's snaps in the team's earlier games that
season (his share with his main team last season in week 1). Nothing here reads a game's own
plays: only the week's roster status is used for the lineup (decision 0098)."""

from __future__ import annotations

import polars as pl

from pcf.experts.war.data import Frames

c = pl.col
SHARE_KEYS = ["pid", "team", "season", "side"]
LINEUP = ["pid", "team", "game_id", "season", "week", "side"]


def unit_games(plays: pl.DataFrame) -> pl.DataFrame:
    """Each unit's value a play in each game (offense EPA; defense minus it), its last-season value
    (`uv0`) and its season to date before the game (`std`; last season's in week 1)."""
    parts = []
    for side, team, sign in (("o", "posteam", 1.0), ("d", "defteam", -1.0)):
        x = plays.group_by(c(team).alias("team"), "game_id", "season", "week").agg(
            K=pl.len(), e=c("epa").sum()
        )
        parts.append(x.with_columns(side=pl.lit(side), e=c("e") * sign))
    g = pl.concat(parts).sort("team", "side", "season", "week")
    over = ["team", "side", "season"]
    g = g.with_columns(
        cumK=c("K").cum_sum().over(over) - c("K"),
        cumE=c("e").cum_sum().over(over) - c("e"),
        uvg=c("e") / c("K"),
    )
    last = (
        g.group_by("team", "side", "season")
        .agg(uv0=c("e").sum() / c("K").sum())
        .with_columns(season=c("season") + 1)
    )
    g = g.join(last, on=["team", "side", "season"], how="left")
    g = g.with_columns(std=pl.when(c("cumK") > 0).then(c("cumE") / c("cumK")).otherwise(c("uv0")))
    return g.select("team", "game_id", "season", "week", "side", "K", "uvg", "uv0", "std", "cumK")


def played_from_snaps(f: Frames) -> pl.DataFrame:
    """(pid, team, game_id, season, week, side, snaps): snap counts, live the morning after."""
    team = f.roster.select("gsis_id", "game_id", "team", "week").unique(["gsis_id", "game_id"])
    x = f.snaps.join(team, on=["gsis_id", "game_id"])
    parts = [x.select(pid="gsis_id", team="team", game_id="game_id", season="season", week="week", side=pl.lit(s), snaps=col)
             for s, col in (("o", "offense_snaps"), ("d", "defense_snaps"))]  # fmt: skip
    return pl.concat(parts).filter(c("snaps") > 0)


def played_from_field(on: pl.DataFrame, f: Frames) -> pl.DataFrame:
    """The same from participation (post-season only): I830's comparison."""
    weeks = f.plays.select("game_id", "week").unique()
    x = on.group_by("pid", "team", "game_id", "season", "side").agg(snaps=pl.len())
    return x.join(weeks, on="game_id").select(
        "pid", "team", "game_id", "season", "week", "side", "snaps"
    )


def lineup(f: Frames, units: pl.DataFrame) -> pl.DataFrame:
    """The expected lineup: every player with roster status ACT that week, for both sides."""
    act = f.roster.filter(c("status") == "ACT").select(
        pid="gsis_id", team="team", game_id="game_id", season="season", week="week"
    )
    act = act.unique(["pid", "game_id"])
    return act.join(units.select("team", "game_id", "side"), on=["team", "game_id"])


def weigh(rows: pl.DataFrame, played: pl.DataFrame, units: pl.DataFrame) -> pl.DataFrame:
    """Each lineup row's weight: his share of the unit's snaps in earlier games this season."""
    team_snaps = played.group_by("team", "game_id", "season", "week", "side").agg(
        total=c("snaps").max()
    )
    cal = (
        units.select("team", "game_id", "side", "season", "week")
        .join(
            team_snaps.select("team", "game_id", "side", "total"),
            on=["team", "game_id", "side"],
            how="left",
        )
        .sort("team", "side", "season", "week")
    )
    cal = cal.with_columns(
        cumT=c("total").fill_null(0).cum_sum().over("team", "side", "season")
        - c("total").fill_null(0)
    )
    x = rows.join(
        cal.select("team", "game_id", "side", "cumT"), on=["team", "game_id", "side"], how="left"
    )
    mine = played.select(*SHARE_KEYS, w2="week", s2="snaps")
    cum = (
        rows.select(LINEUP)
        .join(mine, on=SHARE_KEYS)
        .filter(c("w2") < c("week"))
        .group_by("pid", "game_id", "side")
        .agg(cumk=c("s2").sum())
    )
    x = x.join(cum, on=["pid", "game_id", "side"], how="left")
    # week 1: last season's share with his main team then
    season_tot = team_snaps.group_by("team", "season", "side").agg(T=c("total").sum())
    mine_s = (
        played.group_by(*SHARE_KEYS)
        .agg(s=c("snaps").sum())
        .join(season_tot, on=["team", "season", "side"])
    )
    main = mine_s.sort("s", "team", descending=True).unique(
        ["pid", "season", "side"], keep="first", maintain_order=True
    )
    prev = main.select("pid", "side", season=c("season") + 1, sh0=c("s") / c("T"))
    x = x.join(prev, on=["pid", "season", "side"], how="left")
    x = x.with_columns(
        w=pl.when(c("cumT") > 0)
        .then(c("cumk").fill_null(0) / c("cumT"))
        .otherwise(c("sh0").fill_null(0))
    )
    return x.select(*LINEUP, "w", cumk=c("cumk").fill_null(0))


def project(
    weights: pl.DataFrame, rates: pl.DataFrame, col: str, name: str, by_row: bool = False
) -> pl.DataFrame:
    """(team, game_id, side, name): the sum over the lineup of rate x weight. `rates` is keyed
    (pid, season, side) by the season it was rated on, used for the next one; `by_row` rates are
    already keyed to the game (pid, game_id, side)."""
    if by_row:
        x = weights.join(
            rates.select("pid", "game_id", "side", r=col), on=["pid", "game_id", "side"], how="left"
        )
    else:
        prev = rates.select("pid", "side", season=c("season") + 1, r=col)
        x = weights.join(prev, on=["pid", "season", "side"], how="left")
    return x.group_by("team", "game_id", "side").agg(
        (c("r").fill_null(0) * c("w")).sum().alias(name)
    )


def add(units: pl.DataFrame, proj: pl.DataFrame) -> pl.DataFrame:
    """A projection column on the unit-games (0 where no one on the lineup has a rating)."""
    name = proj.columns[-1]
    return units.join(proj, on=["team", "game_id", "side"], how="left").with_columns(
        c(name).fill_null(0)
    )
