"""scorekeeper's inputs, read a season at a time through the as_of gateway.

A **cell** is one column in one game for one offense: the sum `s` of the values, the count `n` of
plays they apply to, and the sum of squares `ss` (for the sampling noise). Neutral-site games are
flagged and left out of everything the crew effect is fit on (brief, technical calls).
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.scorekeeper.columns import COLUMNS

c = pl.col
ID = "scorekeeper"
FIRST, LAST = 2006, 2024  # the 2025 vault stays closed (brief)
INPUTS = {
    "play": ("pbp", "participation", "ftn"),
    "game": ("schedule",),
    "player_game": ("pfr", "ngs"),
}
PLAY = [
    "game_id", "play_id", "season", "season_type", "play_type", "posteam", "defteam",
    "two_point_attempt", "pass_attempt", "sack", "complete_pass", "incomplete_pass",
    "qb_dropback", "qb_scramble", "solo_tackle", "assist_tackle", "tackled_for_loss",
    "run_location", "run_gap", "pass_location", "pass_length", "air_yards", "yards_after_catch",
    "receiver_player_id", "pass_defense_1_player_id", "qb_hit", "epa", "yards_gained",
    "time_to_throw", "was_pressure", "defense_man_zone_type", "defenders_in_box",
    "ngs_air_yards", "is_drop", "known_at",
]  # fmt: skip
KEYS = ["game_id", "season", "posteam", "defteam", "home_team", "stadium_id", "neutral"]


def _view(season: int, root: Path | None, at: datetime):
    gw = Gateway(TableSource(root=root, seasons=[season]))
    return gw.view(at, "retrospective", INPUTS)


def plays(season: int, root: Path | None = None, at: datetime = END_OF_TIME) -> pl.DataFrame:
    """The season's regular-season runs and passes known at `at`, with their game's stadium."""
    v = _view(season, root, at)
    p = v.table("play", seasons=[season], columns=PLAY)
    missing = [x for x in PLAY if x not in p.columns]
    p = p.with_columns([pl.lit(None).alias(x) for x in missing]).select(PLAY)
    p = p.filter(
        c("season_type") == "REG",
        c("play_type").is_in(["pass", "run"]),
        c("two_point_attempt").fill_null(0) == 0,
        c("posteam").is_not_null(),
    )
    g = v.table("game", seasons=[season])
    g = g.select("game_id", "home_team", "stadium_id", "location")
    p = p.join(g, on="game_id", how="left")
    return p.with_columns(neutral=c("location") == "Neutral").drop(
        "location", "season_type", "two_point_attempt"
    )


def cells_from_plays(p: pl.DataFrame, names: list[str] | None = None) -> pl.DataFrame:
    """Long cells (column, game, offense) from plays; a cell's `known_at` is its latest play's."""
    out = []
    season = p["season"].max() if p.height else None
    for name in names or list(COLUMNS):
        col = COLUMNS[name]
        if season is not None and season < col.first:
            continue
        d = p.filter(col.mask).select(*KEYS, "known_at", v=col.value).drop_nulls("v")
        out.append(
            d.group_by(KEYS)
            .agg(s=c("v").sum(), n=pl.len(), ss=(c("v") ** 2).sum(), known_at=c("known_at").max())
            .with_columns(column=pl.lit(name))
        )
    return pl.concat(out) if out else pl.DataFrame()


def cells(
    root: Path | None = None, first: int = FIRST, last: int = LAST, at: datetime = END_OF_TIME
) -> pl.DataFrame:
    """Every column's cells over `first`..`last`, one season in memory at a time."""
    if last > LAST:
        raise ValueError(f"scorekeeper reads nothing after {LAST}: the 2025 vault is sealed")
    parts = [cells_from_plays(plays(s, root, at)) for s in range(first, last + 1)]
    return pl.concat([x for x in parts if x.height]).sort("column", "season", "game_id", "posteam")


def second_readers(cells_: pl.DataFrame, root: Path | None = None) -> pl.DataFrame:
    """Cells for readers that aren't play columns: PFR's QB hits and pressures (charted from film,
    2018 on), per game and offense over the play-by-play's dropbacks, and Next Gen Stats' time to
    throw (2016 on), the passers' averages weighted by attempts."""
    db = cells_.filter(c("column") == "o_sack").select(*KEYS, "n", "known_at")
    out = []
    for season in sorted(db["season"].unique().to_list()):
        if season < 2016:
            continue
        v = _view(season, root, END_OF_TIME)
        pg = v.table(
            "player_game",
            seasons=[season],
            columns=[
                "game_id", "team", "pfr_pass_times_hit", "pfr_pass_times_pressured",
                "ngs_pass_avg_time_to_throw", "ngs_pass_attempts",
            ],
        )  # fmt: skip
        g = pg.group_by("game_id", posteam="team").agg(
            hit=c("pfr_pass_times_hit").sum(),
            prs=c("pfr_pass_times_pressured").sum(),
            has_pfr=c("pfr_pass_times_hit").is_not_null().any(),
            tt=(c("ngs_pass_avg_time_to_throw") * c("ngs_pass_attempts")).sum(),
            ta=c("ngs_pass_attempts").filter(c("ngs_pass_avg_time_to_throw").is_not_null()).sum(),
        )
        j = db.filter(c("season") == season).join(g, on=["game_id", "posteam"], how="inner")
        if season >= 2018:
            f = j.filter(c("has_pfr"))
            for name, src in (("pfr_hit", "hit"), ("pfr_pressure", "prs")):
                out.append(
                    f.select(
                        *KEYS, s=c(src).cast(pl.Float64), n="n", ss=pl.lit(None, pl.Float64),
                        known_at="known_at", column=pl.lit(name),
                    )
                )  # fmt: skip
        t = j.filter(c("ta") > 0)
        out.append(
            t.select(
                *KEYS, s=c("tt").cast(pl.Float64), n=c("ta").cast(pl.UInt32),
                ss=pl.lit(None, pl.Float64), known_at="known_at", column=pl.lit("ngs_ttt"),
            )
        )  # fmt: skip
    return pl.concat([x.with_columns(c("n").cast(pl.UInt32)) for x in out], how="vertical_relaxed")
