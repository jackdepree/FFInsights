"""One play-by-play table for real and simulated games (MEASURES.md), from the `play` table's pbp part.

Run it once to build `cache/records.parquet` (2006-2024; the 2025 vault is never read),
`cache/games.parquet` (with Elo's expected home margin) and `cache/ep.npy` (the points-value table).
"""

# ruff: noqa: E501
from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"
SEASONS = tuple(range(2006, 2025))
ELO_RUN = "21082e26cec94ea1920081554197d201"

# kinds of play
RUN, PASS, FG, PUNT, PEN, KNEEL, SPIKE, KICKOFF, XP, TWO = range(10)
SCRIM = (RUN, PASS, FG, PUNT, PEN, KNEEL, SPIKE)

DIST_BIN = np.array([0, 0, 1, 2, 3, 3, 3, 4, 4, 4, 5] + [6] * 5 + [7] * 84)  # by yards to go, 0..99


def view(seasons):
    return Gateway(TableSource(seasons=list(seasons))).view(
        END_OF_TIME, "in_season", {"play": ("pbp",), "game": ("schedule", "pregame", "result")}
    )


def games_table() -> pl.DataFrame:
    g = view(SEASONS).table("game", seasons=list(SEASONS))
    return g.filter(c("game_type") == "REG").select(
        "game_id", "season", "week", "kickoff", "home_team", "away_team", "home_score", "away_score", "location"
    ).sort("season", "week", "kickoff", "game_id")  # fmt: skip


OT_LAST_PLAY = 6  # seconds given to the play that ends overtime


def records_season(season: int, games: pl.DataFrame) -> pl.DataFrame:
    p = view([season]).table("play", seasons=[season]).filter(c("season_type") == "REG")
    two = c("two_point_attempt").fill_null(0) == 1
    xp = c("play_type") == "extra_point"
    # some conversions are logged as a play with no down and no two-point flag
    two = two | ((c("play_type") == "no_play") & c("down").is_null() & c("desc").str.contains("TWO-POINT CONVERSION ATTEMPT") & ~c("desc").str.contains("No Play")).fill_null(False)
    ko = (c("play_type") == "kickoff") & (c("kickoff_attempt") == 1)
    scr = c("down").is_not_null() & c("play_type").is_in(["run", "pass", "field_goal", "punt", "no_play", "qb_kneel", "qb_spike"])  # fmt: skip
    kind = (pl.when(two).then(TWO).when(xp).then(XP).when(ko).then(KICKOFF)
            .when(c("play_type") == "run").then(RUN).when(c("play_type") == "pass").then(PASS)
            .when(c("play_type") == "field_goal").then(FG).when(c("play_type") == "punt").then(PUNT)
            .when(c("play_type") == "qb_kneel").then(KNEEL).when(c("play_type") == "qb_spike").then(SPIKE)
            .otherwise(PEN))  # fmt: skip
    r = p.filter((scr | ko | xp | two) & c("posteam").is_not_null()).with_columns(
        kind=kind.cast(pl.Int8),
        half=pl.when(c("qtr") <= 2).then(1).when(c("qtr") <= 4).then(2).otherwise(3).cast(pl.Int8),
        clock=pl.when(c("qtr") <= 4).then(c("half_seconds_remaining")).otherwise(c("quarter_seconds_remaining")).cast(pl.Int32),
    ).sort("game_id", "half", "order_sequence", "play_id")  # fmt: skip
    r = r.with_columns(
        off=(c("posteam") != c("home_team")).cast(pl.Int8),
        pts_off=(c("posteam_score_post") - c("posteam_score")).fill_null(0).cast(pl.Int8),
        pts_def=(c("defteam_score_post") - c("defteam_score")).fill_null(0).cast(pl.Int8),
    )
    # one game has two scoring plays logged twice (31-17 reads as 37-23): drop the second copies
    dup = (c("game_id") == "2011_13_DET_NO") & (c("off") == 1) & (((c("clock") == 710) & (c("pts_def") == 6)) | ((c("clock") == 152) & (c("pts_off") == 6)))
    r = r.filter(~dup)
    k = ["game_id", "half"]
    nxt = lambda x: c(x).shift(-1).over(k)  # noqa: E731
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
        yards=pl.when(c("play_type").is_in(["run", "pass", "qb_kneel", "qb_spike"])).then(c("yards_gained").fill_null(0)).otherwise(0).cast(pl.Int16),
    )  # fmt: skip
    r = r.with_columns(
        # a half's last play has no next state: take its own yards, punt 40, a missed kick 7 back
        flip=pl.when(c("end")).then(c("tov") | c("kind").is_in([PUNT])).otherwise(c("flip")),
        dt=(c("clock") - c("clock1").fill_null(0)).clip(0).cast(pl.Int16),
        # sudden death ends the half at the deciding play: it did not use the rest of the clock
        new=(c("series1") != c("series")).fill_null(False),
    )
    decided = c("end") & (c("half") == 3) & ((c("pts_off") > 0) | (c("pts_def") > 0) | c("tov") | ((c("down") == 4) & (c("kind") != PUNT)))
    r = r.with_columns(dt=pl.when(decided).then(pl.min_horizontal(c("dt"), pl.lit(OT_LAST_PLAY))).otherwise(c("dt")).cast(pl.Int16))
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
        to_off=own.then(c("home_timeouts_remaining")).otherwise(c("away_timeouts_remaining")).fill_null(3).cast(pl.Int8),
        to_def=own.then(c("away_timeouts_remaining")).otherwise(c("home_timeouts_remaining")).fill_null(3).cast(pl.Int8),
        used_h=(c("home_timeouts_remaining") - c("h1")).clip(0).fill_null(0).cast(pl.Int8),
        used_a=(c("away_timeouts_remaining") - c("a1")).clip(0).fill_null(0).cast(pl.Int8),
    )  # fmt: skip
    r = r.with_columns(
        used_off=own.then(c("used_h")).otherwise(c("used_a")),
        used_def=own.then(c("used_a")).otherwise(c("used_h")),
        safety_kick=((c("kind") == KICKOFF) & (c("pts_def").shift(1).over(k) == 2)).fill_null(False),
    )
    ko_line = 30 if season < 2011 else 35
    return r.select(
        "game_id", pl.lit(season).alias("season"), "kind", "half", "clock", "off",
        down=c("down").fill_null(0).cast(pl.Int8), togo=c("ydstogo").fill_null(0).clip(0, 99).cast(pl.Int8),
        yl=c("yardline_100").fill_null(35).cast(pl.Int8), sd=c("score_differential").fill_null(0).cast(pl.Int16),
        to_off="to_off", to_def="to_def", yards="yards", tov="tov",
        no_huddle=(c("no_huddle").fill_null(0) == 1), dt="dt", pts_off="pts_off", pts_def="pts_def", flip="flip", end="end",
        y1=c("y1").cast(pl.Int8), d1=c("d1").fill_null(0).cast(pl.Int8), new="new", used_off="used_off", used_def="used_def",
        touchback=(c("touchback").fill_null(0) == 1), safety_kick="safety_kick", ko_line=pl.lit(ko_line),
    )  # fmt: skip


def ep_table(r: pl.DataFrame) -> np.ndarray:
    """EP[down 1-4, distance bin, 5-yard field bin]: the mean next score in the half for the offense
    (touchdown 7, field goal 3, safety 2), fit on 2006-2011."""
    x = r.filter(c("season") <= 2011)
    sign = 1 - 2 * c("off").cast(pl.Int32)
    val = (pl.when(c("kind").is_in([XP, TWO])).then(None).when(c("pts_off") == 6).then(7 * sign)
           .when(c("pts_def") == 6).then(-7 * sign).when(c("pts_off") == 3).then(3 * sign)
           .when(c("pts_def") == 2).then(-2 * sign).otherwise(None))  # fmt: skip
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
    return (s + 30 * prior[:, None, :]) / (n + 30)


def elo_gap(games: pl.DataFrame) -> pl.DataFrame:
    """Elo's expected home margin: the pinned history for 2016-2024; for 2012-2015 the same margin
    expert refit on earlier seasons only. Returns game_id, gap, and the refit beside the pin."""
    from pcf.config import get_config
    from pcf.experts.elo.model import EloMargin

    hist = pl.read_parquet(get_config().zone("outputs") / "elo" / "margin" / ELO_RUN / "history.parquet").select("game_id", pin="mean")  # fmt: skip
    gw = Gateway(TableSource(seasons=list(range(1999, 2025))))
    v = gw.view(END_OF_TIME, "in_season", EloMargin.inputs)
    g = v.table("game").filter(c("season").is_between(2006, 2024), c("game_type") == "REG")
    moments = g.select("game_id", "season", "week", "kickoff", moment=c("kickoff"))
    ex = EloMargin()
    feats = ex.features_history(v, moments)
    y = ex.target(v).select("game_id", "y")
    rows = feats.drop([x for x in ("season", "week") if x in feats.columns]).join(
        moments.select("game_id", "season"), on="game_id").join(y, on="game_id")  # fmt: skip
    out = []
    for s in range(2012, 2025):
        train = rows.filter(c("season") < s).with_columns(weight=pl.lit(1.0)).drop_nulls(list(ex.x))
        model = ex.fit(train)
        test = rows.filter(c("season") == s)
        out.append(ex.predict(model, test).select("game_id", refit="mean"))
    return pl.concat(out).join(hist, on="game_id", how="left").with_columns(gap=pl.coalesce("pin", "refit"))  # fmt: skip


def build() -> None:
    CACHE.mkdir(exist_ok=True)
    (CACHE / ".gitignore").write_text("*\n")
    games = games_table()
    rec = pl.concat([records_season(s, games) for s in SEASONS])
    gap = elo_gap(games)
    both = gap.drop_nulls(["pin", "refit"])
    print(f"Elo refit beside the pin, 2016-2024: {both.height} games, r {np.corrcoef(both['pin'], both['refit'])[0, 1]:.4f}, "
          f"mean |difference| {(both['pin'] - both['refit']).abs().mean():.3f} points")  # fmt: skip
    games = games.join(gap.select("game_id", "gap"), on="game_id", how="left")
    rec.write_parquet(CACHE / "records.parquet")
    games.write_parquet(CACHE / "games.parquet")
    np.save(CACHE / "ep.npy", ep_table(rec))
    print(rec.height, "records;", games.height, "games")


if __name__ == "__main__":
    build()
