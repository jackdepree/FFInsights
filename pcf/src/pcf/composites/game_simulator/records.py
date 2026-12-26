"""One play-by-play table for real and simulated games, and what else the simulator reads
(projects/game-simulator/explore/MEASURES.md). Everything comes through the `as_of` gateway."""

# ruff: noqa: E501

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway
from pcf.experts.elo.model import EloMargin

c = pl.col

# kinds of play
RUN, PASS, FG, PUNT, PEN, KNEEL, SPIKE, KICKOFF, XP, TWO = range(10)
SCRIM = (RUN, PASS, FG, PUNT, PEN, KNEEL, SPIKE)

# by yards to go, 0..99
DIST_BIN = np.array([0, 0, 1, 2, 3, 3, 3, 4, 4, 4, 5] + [6] * 5 + [7] * 84)

OT_LAST_PLAY = 6  # seconds given to the play that ends overtime
FIRST_PINNED = 2016  # Elo's pinned walk-forward margin history starts here
ROUND_TWO_ELO_FIRST = 2006  # round two refit 2012-2015 on seasons from here
EP_FIRST, EP_LAST = 2006, 2011  # the points-value table for 2012 on
EP_SHRINK = 30
ELO_OUTPUT = {"elo/margin": 1}
INPUTS = {"play": ("pbp",), "game": ("schedule", "pregame", "result")}


def view(gateway: Gateway):
    return gateway.view(END_OF_TIME, "in_season", INPUTS)


def games_table(gateway: Gateway, seasons: Sequence[int]) -> pl.DataFrame:
    g = view(gateway).table("game", seasons=list(seasons))
    return (
        g.filter(c("game_type") == "REG")
        .select(
            "game_id",
            "season",
            "week",
            "kickoff",
            "home_team",
            "away_team",
            "home_score",
            "away_score",
            "location",
        )  # fmt: skip
        .sort("season", "week", "kickoff", "game_id")
    )


def records_season(gateway: Gateway, season: int) -> pl.DataFrame:
    """One season's plays in the simulator's columns: what happened on each and the state after it."""
    p = view(gateway).table("play", seasons=[season]).filter(c("season_type") == "REG")
    two = c("two_point_attempt").fill_null(0) == 1
    xp = c("play_type") == "extra_point"
    # some conversions are logged as a play with no down and no two-point flag
    two = two | (
        (c("play_type") == "no_play")
        & c("down").is_null()
        & c("desc").str.contains("TWO-POINT CONVERSION ATTEMPT")
        & ~c("desc").str.contains("No Play")
    ).fill_null(False)
    ko = (c("play_type") == "kickoff") & (c("kickoff_attempt") == 1)
    scr = c("down").is_not_null() & c("play_type").is_in(
        ["run", "pass", "field_goal", "punt", "no_play", "qb_kneel", "qb_spike"]
    )
    kind = (
        pl.when(two).then(TWO).when(xp).then(XP).when(ko).then(KICKOFF)
        .when(c("play_type") == "run").then(RUN).when(c("play_type") == "pass").then(PASS)
        .when(c("play_type") == "field_goal").then(FG).when(c("play_type") == "punt").then(PUNT)
        .when(c("play_type") == "qb_kneel").then(KNEEL).when(c("play_type") == "qb_spike")
        .then(SPIKE).otherwise(PEN)
    )  # fmt: skip
    r = (
        p.filter((scr | ko | xp | two) & c("posteam").is_not_null())
        .with_columns(
            kind=kind.cast(pl.Int8),
            half=pl.when(c("qtr") <= 2)
            .then(1)
            .when(c("qtr") <= 4)
            .then(2)
            .otherwise(3)
            .cast(pl.Int8),
            clock=pl.when(c("qtr") <= 4)
            .then(c("half_seconds_remaining"))
            .otherwise(c("quarter_seconds_remaining"))
            .cast(pl.Int32),
        )  # fmt: skip
        .sort("game_id", "half", "order_sequence", "play_id")
    )
    r = r.with_columns(
        off=(c("posteam") != c("home_team")).cast(pl.Int8),
        pts_off=(c("posteam_score_post") - c("posteam_score")).fill_null(0).cast(pl.Int8),
        pts_def=(c("defteam_score_post") - c("defteam_score")).fill_null(0).cast(pl.Int8),
    )
    # one game has two scoring plays logged twice (31-17 reads as 37-23): drop the second copies
    dup = (
        (c("game_id") == "2011_13_DET_NO")
        & (c("off") == 1)
        & (
            ((c("clock") == 710) & (c("pts_def") == 6))
            | ((c("clock") == 152) & (c("pts_off") == 6))
        )
    )
    r = r.filter(~dup)
    k = ["game_id", "half"]

    def nxt(x: str) -> pl.Expr:
        return c(x).shift(-1).over(k)

    r = r.with_columns(
        end=nxt("posteam").is_null(),
        flip=(nxt("posteam") != c("posteam")).fill_null(False),
        y1=nxt("yardline_100"),
        d1=nxt("down"),
        series1=nxt("series"),
        clock1=nxt("clock"),
        h1=nxt("home_timeouts_remaining"),
        a1=nxt("away_timeouts_remaining"),
        tov=((c("interception").fill_null(0) == 1) | (c("fumble_lost").fill_null(0) == 1)),
        yards=pl.when(c("play_type").is_in(["run", "pass", "qb_kneel", "qb_spike"]))
        .then(c("yards_gained").fill_null(0)).otherwise(0).cast(pl.Int16),
    )  # fmt: skip
    r = r.with_columns(
        # a half's last play has no next state: take its own yards, punt 40, a missed kick 7 back
        flip=pl.when(c("end")).then(c("tov") | c("kind").is_in([PUNT])).otherwise(c("flip")),
        dt=(c("clock") - c("clock1").fill_null(0)).clip(0).cast(pl.Int16),
        # sudden death ends the half at the deciding play: it did not use the rest of the clock
        new=(c("series1") != c("series")).fill_null(False),
    )
    decided = (
        c("end")
        & (c("half") == 3)
        & (
            (c("pts_off") > 0)
            | (c("pts_def") > 0)
            | c("tov")
            | ((c("down") == 4) & (c("kind") != PUNT))
        )
    )
    r = r.with_columns(
        dt=pl.when(decided).then(pl.min_horizontal(c("dt"), pl.lit(OT_LAST_PLAY)))
        .otherwise(c("dt")).cast(pl.Int16)
    )  # fmt: skip
    y0 = c("yardline_100")
    r = r.with_columns(
        y1=pl.when(c("y1").is_not_null()).then(c("y1"))
        .when(c("kind") == PUNT).then((100 - (y0 - 40)).clip(1, 99))
        .when(c("kind") == KICKOFF).then(75)
        .when(c("flip")).then((100 - (y0 - c("yards"))).clip(1, 99))
        .otherwise((y0 - c("yards")).clip(1, 99)),
        d1=pl.when(c("d1").is_not_null()).then(c("d1")).otherwise((c("down") + 1).clip(1, 4)),
    )  # fmt: skip
    own = pl.when(c("off") == 0)
    r = r.with_columns(
        to_off=own.then(c("home_timeouts_remaining")).otherwise(c("away_timeouts_remaining"))
        .fill_null(3).cast(pl.Int8),
        to_def=own.then(c("away_timeouts_remaining")).otherwise(c("home_timeouts_remaining"))
        .fill_null(3).cast(pl.Int8),
        used_h=(c("home_timeouts_remaining") - c("h1")).clip(0).fill_null(0).cast(pl.Int8),
        used_a=(c("away_timeouts_remaining") - c("a1")).clip(0).fill_null(0).cast(pl.Int8),
    )  # fmt: skip
    r = r.with_columns(
        used_off=own.then(c("used_h")).otherwise(c("used_a")),
        used_def=own.then(c("used_a")).otherwise(c("used_h")),
        safety_kick=((c("kind") == KICKOFF) & (c("pts_def").shift(1).over(k) == 2)).fill_null(
            False
        ),
    )
    ko_line = 30 if season < 2011 else 35
    return r.select(
        "game_id", pl.lit(season).alias("season"), "kind", "half", "clock", "off",
        down=c("down").fill_null(0).cast(pl.Int8),
        togo=c("ydstogo").fill_null(0).clip(0, 99).cast(pl.Int8),
        yl=c("yardline_100").fill_null(35).cast(pl.Int8),
        sd=c("score_differential").fill_null(0).cast(pl.Int16),
        to_off="to_off", to_def="to_def", yards="yards", tov="tov",
        no_huddle=(c("no_huddle").fill_null(0) == 1), dt="dt", pts_off="pts_off",
        pts_def="pts_def", flip="flip", end="end",
        y1=c("y1").cast(pl.Int8), d1=c("d1").fill_null(0).cast(pl.Int8), new="new",
        used_off="used_off", used_def="used_def",
        touchback=(c("touchback").fill_null(0) == 1), safety_kick="safety_kick",
        ko_line=pl.lit(ko_line),
    )  # fmt: skip


def ep_seasons(season: int) -> tuple[int, int]:
    """The seasons the points-value table of a simulated season is fit on: always earlier ones.
    From 2012 on it is round two's table (2006-2011); before that, the six seasons before."""
    return (EP_FIRST, EP_LAST) if season > EP_LAST else (season - 6, season - 1)


def ep_table(r: pl.DataFrame, first: int, last: int) -> np.ndarray:
    """EP[down 1-4, distance bin, 5-yard field bin]: the mean next score in the half for the
    offense (touchdown 7, field goal 3, safety 2), fit on seasons `first` to `last`."""
    x = r.filter(c("season").is_between(first, last))
    sign = 1 - 2 * c("off").cast(pl.Int32)
    val = (
        pl.when(c("kind").is_in([XP, TWO])).then(None)
        .when(c("pts_off") == 6).then(7 * sign)
        .when(c("pts_def") == 6).then(-7 * sign)
        .when(c("pts_off") == 3).then(3 * sign)
        .when(c("pts_def") == 2).then(-2 * sign).otherwise(None)
    )  # fmt: skip
    x = x.with_columns(next=val.backward_fill().over("game_id", "half").fill_null(0))
    x = x.filter(c("kind").is_in(SCRIM), c("down") > 0)
    down = x["down"].to_numpy() - 1
    dist = DIST_BIN[x["togo"].to_numpy()]
    fb = (x["yl"].to_numpy().astype(int) - 1) // 5
    y = (x["next"].to_numpy() * (1 - 2 * x["off"].to_numpy().astype(int))).astype(float)
    s, n = np.zeros((4, 8, 20)), np.zeros((4, 8, 20))
    np.add.at(s, (down, dist, fb), y)
    np.add.at(n, (down, dist, fb), 1)
    prior = s.sum(1) / np.maximum(n.sum(1), 1)  # down x field
    return (s + EP_SHRINK * prior[:, None, :]) / (n + EP_SHRINK)


def elo_rows(gateway: Gateway, last: int) -> pl.DataFrame:
    """The Elo margin expert's features and outcome for every regular-season game to `last`."""
    v = gateway.view(END_OF_TIME, "in_season", EloMargin.inputs)
    g = v.table("game").filter(c("season") <= last, c("game_type") == "REG")
    moments = g.select("game_id", "season", "week", "kickoff", moment=c("kickoff"))
    ex = EloMargin()
    feats = ex.features_history(v, moments)
    y = ex.target(v).select("game_id", "y")
    drop = [x for x in ("season", "week") if x in feats.columns]
    return (
        feats.drop(drop)
        .join(moments.select("game_id", "season"), on="game_id")
        .join(y, on="game_id")
    )


def elo_gaps(gateway: Gateway, seasons: Sequence[int]) -> pl.DataFrame:
    """Elo's expected home margin for each game of `seasons`, from earlier seasons only: the pinned
    walk-forward history from 2016; before that the same expert refit on the seasons before (for
    2012-2015 from 2006 on, as round two did). Columns: game_id, gap."""
    rows = elo_rows(gateway, max(seasons))
    out = []
    ex = EloMargin()
    for s in seasons:
        if s >= FIRST_PINNED:
            continue
        train = rows.filter(c("season") < s)
        if s > EP_LAST:
            train = train.filter(c("season") >= ROUND_TWO_ELO_FIRST)
        train = train.with_columns(weight=pl.lit(1.0)).drop_nulls(list(ex.x))
        out.append(
            ex.predict(ex.fit(train), rows.filter(c("season") == s)).select("game_id", gap="mean")
        )
    pinned = [s for s in seasons if s >= FIRST_PINNED]
    if pinned:
        hist = gateway.view(END_OF_TIME, "in_season", ELO_OUTPUT).output("elo/margin")
        ids = rows.filter(c("season").is_in(pinned)).select("game_id", "season")
        joined = ids.join(hist.select("game_id", gap="mean"), on="game_id", how="left")
        # a season the pinned history doesn't reach (the vault's) is refit on the seasons before
        missing = joined.group_by("season").agg(n=c("gap").count()).filter(c("n") == 0)["season"]
        out.append(joined.filter(~c("season").is_in(missing.implode())).select("game_id", "gap"))
        for s in sorted(missing):
            train = rows.filter(c("season") < s, c("season") >= ROUND_TWO_ELO_FIRST)
            train = train.with_columns(weight=pl.lit(1.0)).drop_nulls(list(ex.x))
            test = rows.filter(c("season") == s)
            out.append(ex.predict(ex.fit(train), test).select("game_id", gap="mean"))
    return pl.concat(out)
