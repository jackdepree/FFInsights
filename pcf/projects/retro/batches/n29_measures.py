# ruff: noqa: E501
"""N29's measures for H311 and H312, frozen as N29_bets.md writes them (no name is read here)."""

from __future__ import annotations

from functools import cache

import numpy as np
from n17_common import read_to_last
from n29_common import (  # fmt: skip
    LAST,
    c,
    data_dir,
    pbp,
    pl,
    positions,
    roster,
    seasons_table,
    throws,
)

from pcf.composites.player_opportunity import model as M
from pcf.validation.crossed import earlier_expected

AIR = [0, 3, 6]  # short-throw bands: behind the line, 0-2, 3-5, 6-9 air yards
FIELD = [11, 26, 51, 81]


@cache
def short_catches() -> pl.DataFrame:
    """Completions under 10 air yards with yards after the catch over an earlier-seasons expectation (2009 on)."""
    d = pbp(2006)
    d = d.filter(
        (c("complete_pass") == 1)
        & (c("air_yards") < 10)
        & c("yards_after_catch").is_not_null()
        & c("receiver_player_id").is_not_null()
    )
    d = d.with_columns(
        air=c("air_yards").cut(AIR, left_closed=True, include_breaks=False).cast(pl.String),
        field=c("yardline_100").cut(FIELD, left_closed=True, include_breaks=False).cast(pl.String),
        down=c("down").fill_null(0).cast(pl.Int32),
        loc=c("pass_location").fill_null("middle"),
        yac=c("yards_after_catch").cast(pl.Float64),
        gain20=(c("yards_gained") >= 20).cast(pl.Float64),
    )  # fmt: skip
    keys = [["air", "down", "field", "loc"], ["air", "down"], ["air"]]
    a = (
        earlier_expected(d, "yac", keys, range(2009, LAST + 1))
        .with_columns(yac_oe=c("yac") - c("expected"))
        .drop("expected")
    )
    return (
        earlier_expected(a, "gain20", keys, range(2009, LAST + 1))
        .with_columns(g20_oe=c("gain20") - c("expected"))
        .drop("expected")
    )


def yacoe(min_n: int = 25) -> pl.DataFrame:
    """gsis_id, season: mean yards after the catch over expected on short throws, the season's mean taken out."""
    d = short_catches()
    d = d.with_columns(
        yac_c=c("yac_oe") - c("yac_oe").mean().over("season"),
        g_c=c("g20_oe") - c("g20_oe").mean().over("season"),
    )
    return (
        d.group_by(gsis_id="receiver_player_id", season="season")
        .agg(n=pl.len(), yacoe=c("yac_c").mean(), g20=c("g_c").mean())
        .filter(c("n") >= min_n)
    )


def target_rows() -> pl.DataFrame:
    """FTN-charted targets 2022 on with `designed` (screen, play action, motion, or thrown behind the line)."""
    f = seasons_table(
        "play",
        "ftn",
        range(2022, LAST + 1),
        ["game_id", "play_id", "is_screen_pass", "is_play_action", "is_motion"],
    )
    d = throws(pbp(2022)).filter(c("receiver_player_id").is_not_null())
    d = d.join(f.with_columns(c("play_id").cast(pl.Int64)), on=["game_id", "play_id"], how="inner")
    return d.with_columns(
        designed=(c("is_screen_pass").fill_null(False) | c("is_play_action").fill_null(False) | c("is_motion").fill_null(False)
                  | (c("air_yards").fill_null(0) < 0)).cast(pl.Float64),
    )  # fmt: skip


@cache
def scheme_scores(min_targets: int = 40) -> pl.DataFrame:
    """gsis_id, season, designed share, average depth, and `scheme`: the share left after depth and position (within the season)."""
    d = target_rows()
    g = d.group_by(gsis_id="receiver_player_id", season="season").agg(
        n=pl.len(), share=c("designed").mean(), adot=c("air_yards").mean()
    )
    g = g.join(positions(roster()).select("gsis_id", "season", "pos"), on=["gsis_id", "season"])
    g = g.filter((c("n") >= min_targets) & c("pos").is_in(["WR", "TE", "RB"])).sort(
        "season", "gsis_id"
    )
    out = []
    for s in sorted(g["season"].unique().to_list()):
        x = g.filter(c("season") == s)
        X = (
            x.select(
                "adot",
                wr=(c("pos") == "WR").cast(pl.Float64),
                te=(c("pos") == "TE").cast(pl.Float64),
            )
            .to_numpy()
            .astype(float)
        )
        y = x["share"].to_numpy()
        out.append(x.with_columns(scheme=pl.Series(y - M.predict(M.ols(X, y), X))))
    return pl.concat(out)


@cache
def own_scores(min_targets: int = 40) -> pl.DataFrame:
    """gsis_id, season (2017 on): NGS separation less what depth and position explain, fit on earlier seasons."""
    n = read_to_last(data_dir() / "raw" / "nflverse" / "ngs_receiving" / "ngs_receiving.parquet")
    n = n.filter(
        (c("week") == 0)
        & (c("season_type") == "REG")
        & (c("season") <= LAST)
        & (c("targets") >= min_targets)
    )
    n = n.filter(c("player_position").is_in(["WR", "TE", "RB"])).select(
        gsis_id="player_gsis_id", season=c("season").cast(pl.Int32), sep="avg_separation", adot="avg_intended_air_yards", pos="player_position"
    ).drop_nulls().sort("season", "gsis_id")  # fmt: skip
    n = n.with_columns(
        adot2=c("adot") ** 2,
        wr=(c("pos") == "WR").cast(pl.Float64),
        te=(c("pos") == "TE").cast(pl.Float64),
    )
    feats = ["adot", "adot2", "wr", "te"]
    out = []
    for s in range(2017, LAST + 1):
        tr, te = n.filter(c("season") < s), n.filter(c("season") == s)
        b = M.ols(tr.select(feats).to_numpy(), tr["sep"].to_numpy())
        out.append(
            te.with_columns(
                own=pl.Series(te["sep"].to_numpy() - M.predict(b, te.select(feats).to_numpy()))
            )
        )
    return pl.concat(out).select("gsis_id", "season", "sep", "adot", "pos", "own")


__all__ = ["short_catches", "yacoe", "target_rows", "scheme_scores", "own_scores", "np"]
