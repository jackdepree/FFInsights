"""The build's inputs, read through the gateway: draft picks, each player's season of snaps and
opportunities, and contracts. The vault season is never read (`LAST`).

Usage is a player's share of his team's regular-season snaps on his side (special teams for K, P and
LS) over the season's games; 0 with no snaps. Relative usage divides it by the median usage of his
position group's drafted starters, capped at 1.5. **The benchmarks are fit on earlier seasons
only** (W27), so they're computed per prediction.
"""

from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
FIRST = 2013  # snap counts
LAST = 2024  # the vault (2025) is never read
LIVE_CLASS = 2026
INPUTS = {
    "draft_pick": ("pick",),
    "contract": ("signed",),
    "player_game": ("roster", "snaps", "stats"),
}
GROUP = {
    "QB": "QB", "RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE",
    "T": "OL", "OT": "OL", "G": "OL", "OG": "OL", "C": "OL", "OL": "OL",
    "DT": "IDL", "NT": "IDL", "DL": "IDL", "DE": "EDGE", "OLB": "EDGE",
    "LB": "LB", "ILB": "LB", "MLB": "LB",
    "DB": "DB", "CB": "DB", "S": "DB", "SS": "DB", "FS": "DB", "SAF": "DB",
    "K": "ST", "P": "ST", "LS": "ST",
}  # fmt: skip
GROUPS = ("QB", "RB", "WR", "TE", "OL", "IDL", "EDGE", "LB", "DB", "ST")
SIDE = {g: "off" for g in ("QB", "RB", "WR", "TE", "OL")} | {
    g: "def" for g in ("IDL", "EDGE", "LB", "DB")
} | {"ST": "st"}  # fmt: skip
STARTERS = {"QB": 1, "RB": 1, "WR": 3, "TE": 1, "OL": 5, "IDL": 2, "EDGE": 2, "LB": 2, "DB": 5,
            "ST": 3}  # fmt: skip
# Incumbents by roster label (rosters call the front seven DL or LB), and rookies the same way
ROOM = {k: v for k, v in GROUP.items() if v not in ("IDL", "EDGE", "LB")} | {
    "DT": "DL", "NT": "DL", "DL": "DL", "DE": "DL", "LB": "LB", "ILB": "LB", "MLB": "LB",
    "OLB": "LB",
}  # fmt: skip
ROOM_N = {"QB": 1, "RB": 1, "WR": 3, "TE": 1, "OL": 5, "DL": 4, "LB": 2, "DB": 5, "ST": 3}
ROOM_SIDE = {"QB": "off", "RB": "off", "WR": "off", "TE": "off", "OL": "off", "DL": "def",
             "LB": "def", "DB": "def", "ST": "st"}  # fmt: skip


def games_in(season: pl.Expr) -> pl.Expr:
    return pl.when(season >= 2021).then(17).otherwise(16)


def usage_of(side: pl.Expr) -> pl.Expr:
    """His season usage on a side, from the summed per-game shares."""
    snaps = pl.when(side == "off").then(c("off")).when(side == "def").then(c("deff"))
    return snaps.otherwise(c("st")) / games_in(c("season"))


class Frames:
    """Everything the build reads, once. `at` views rebuild point-in-time slices."""

    def __init__(self, gateway: Gateway | None = None):
        self.gateway = gateway or Gateway(TableSource(seasons=range(2000, LAST + 1)))

    def view(self, at: datetime = END_OF_TIME):
        return self.gateway.view(at, "offseason_events", INPUTS)


def picks(view) -> pl.DataFrame:
    """Drafted players from 2000: class, pick, round, position group, room, team and id. A pick
    with no nflverse id keeps a stand-in one (he has no snaps, so he counts 0)."""
    d = view.table("draft_pick").filter(c("season") >= 2000)
    return d.select(
        cls=c("season"), pick="pick", round="round", team="team", raw="position",
        gsis_id=c("gsis_id").fill_null(pl.format("x{}_{}", "season", "pick")),
        group=c("position").replace_strict(GROUP, default=None, return_dtype=pl.String),
        room=c("position").replace_strict(ROOM, default=None, return_dtype=pl.String),
        known_at="known_at",
    ).filter(c("group").is_not_null())  # fmt: skip


def draft_moment(view_all, cls: int) -> datetime:
    """The moment class `cls`'s picks are known (the day after its draft)."""
    d = view_all.table("draft_pick", seasons=[cls])
    if d.is_empty():
        raise ValueError(f"no draft picks for {cls}")
    return d["known_at"].max()


def player_seasons(view) -> pl.DataFrame:
    """One row per player and season from 2013: summed snap shares (off, deff, st), team, roster
    position, every team, and targets plus carries (`opps`), regular season, as known."""
    pg = view.table("player_game", seasons=list(range(FIRST, LAST + 1)))
    week = c("game_id").str.split("_").list.get(1).cast(pl.Int32)
    pg = pg.filter(week <= pl.when(c("season") >= 2021).then(18).otherwise(17))
    pg = pg.filter(
        c("offense_pct").is_not_null()
        | c("defense_pct").is_not_null()
        | c("st_pct").is_not_null()
        | c("targets").is_not_null()
        | c("carries").is_not_null()
    )
    return pg.group_by("gsis_id", "season").agg(
        off=c("offense_pct").fill_null(0).sum(),
        deff=c("defense_pct").fill_null(0).sum(),
        st=c("st_pct").fill_null(0).sum(),
        team=c("team").drop_nulls().mode().sort().first(),
        rpos=c("position").drop_nulls().mode().sort().first(),
        teams=c("team").drop_nulls().unique(),
        opps=(c("targets").fill_null(0) + c("carries").fill_null(0)).sum(),
    )


def benchmarks(ps: pl.DataFrame, drafted: pl.DataFrame, before: int) -> dict[str, float]:
    """Each group's median usage of its drafted starters, seasons < `before`."""
    d = ps.filter(c("season") < before).join(
        drafted.select("gsis_id", "group").unique("gsis_id"), on="gsis_id"
    )
    d = d.with_columns(u=usage_of(c("group").replace_strict(SIDE)))
    d = d.with_columns(rk=c("u").rank("ordinal", descending=True).over("team", "season", "group"))
    top = d.filter(c("rk") <= c("group").replace_strict(STARTERS))
    return dict(top.group_by("group").agg(c("u").median()).iter_rows())


def gone(contracts: pl.DataFrame, incumbents: pl.DataFrame) -> pl.DataFrame:
    """For incumbents (gsis_id, season, team): is he gone before the next season's draft, as
    contracts say: his latest deal signed by `season` ran out after it, and he signed none with
    the same team in `season` + 1."""
    k = contracts.select("gsis_id", signed=c("season"), years=c("years").fill_null(1),
                         with_=c("team"))  # fmt: skip
    j = incumbents.select("gsis_id", "season", "team").join(k, on="gsis_id", how="inner")
    last = j.filter(c("signed") <= c("season")).filter(
        c("signed") == c("signed").max().over("gsis_id", "season")
    )
    ran_out = last.group_by("gsis_id", "season").agg(
        ran_out=(c("signed") + c("years") - 1).max() <= c("season").first()
    )
    again = j.filter(
        (c("signed") == c("season") + 1) & c("with_").str.split("/").list.contains(c("team"))
    ).select("gsis_id", "season", again=pl.lit(True)).unique()
    out = incumbents.join(ran_out, on=["gsis_id", "season"], how="left").join(
        again, on=["gsis_id", "season"], how="left"
    )
    return out.with_columns(
        gone=c("ran_out").fill_null(False) & ~c("again").fill_null(False),
        has_contract=c("ran_out").is_not_null(),
    ).drop("ran_out", "again")


def room_vacancy(ps: pl.DataFrame, contracts: pl.DataFrame, cls: int) -> pl.DataFrame:
    """The room class `cls`'s rookies join, known at its draft: for each team and coarse group,
    one minus the summed relative usage (capped at 1 each) of its top-N players of season `cls`-1
    still under contract, over N. `held` is the departed players' share."""
    inc = ps.filter(c("season") < cls).with_columns(
        room=c("rpos").replace_strict(ROOM, default=None, return_dtype=pl.String)
    )
    inc = inc.filter(c("room").is_not_null() & c("team").is_not_null())
    inc = inc.with_columns(u=usage_of(c("room").replace_strict(ROOM_SIDE)))
    inc = inc.with_columns(rk=c("u").rank("ordinal", descending=True).over("team", "season", "room"))
    top = inc.filter(c("rk") <= c("room").replace_strict(ROOM_N))
    bench = dict(top.group_by("room").agg(c("u").median()).iter_rows())
    last = inc.filter(c("season") == cls - 1).with_columns(
        r=(c("u") / c("room").replace_strict(bench, return_dtype=pl.Float64)).clip(0, 1)
    )
    last = gone(contracts, last)
    stay = last.filter(~c("gone"))
    stay = stay.with_columns(rk=c("r").rank("ordinal", descending=True).over("team", "room"))
    stay = stay.filter(c("rk") <= c("room").replace_strict(ROOM_N))
    held = stay.group_by("team", "room").agg(s=c("r").sum())
    rooms = last.select("team", "room").unique()
    out = rooms.join(held, on=["team", "room"], how="left").with_columns(
        vac=1 - c("s").fill_null(0) / c("room").replace_strict(ROOM_N)
    )
    return out.select("team", "room", "vac", cls=pl.lit(cls, dtype=pl.Int32))


def career_rows(
    drafted: pl.DataFrame, ps: pl.DataFrame, bench: dict[str, float], last: int = LAST
) -> pl.DataFrame:
    """One row per drafted player (class 2013 on) and career year 1-4 whose season is <= `last`,
    with his usage and relative usage (0 if he has no snaps that season)."""
    base = drafted.filter(c("cls") >= FIRST)
    rows = pl.concat(
        [base.with_columns(k=pl.lit(k), season=c("cls") + k - 1) for k in range(1, 5)]
    ).filter(c("season") <= last)
    have = ps.select("gsis_id", "season", "off", "deff", "st")
    rows = rows.join(have, on=["gsis_id", "season"], how="left").with_columns(
        c("off", "deff", "st").fill_null(0.0)
    )
    rows = rows.with_columns(u=usage_of(c("group").replace_strict(SIDE)))
    rel = c("u") / c("group").replace_strict(bench, default=None, return_dtype=pl.Float64)
    return rows.with_columns(rel=rel.clip(0, 1.5)).drop("off", "deff", "st").sort(
        "cls", "pick", "k"
    )


def keys_shuffle(values: np.ndarray, keys: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """`values` shuffled within each key."""
    out = values.copy()
    for k in np.unique(keys):
        i = np.flatnonzero(keys == k)
        out[i] = rng.permutation(values[i])
    return out
