"""Aging's inputs, read once through the gateway (retrospective views, every season to 2024) and
cached in `interim/aging_build/` (decision 0056, call 1).

- `games()`: one row per player-game on a regular-season game-day roster, 2002-2024: team,
  position group, the touch share's num and den (his and his team's), the snap share's on his side
  (2013 on), efficiency's num and den (EPA a dropback, a carry, a target, from play-by-play), PPR
  points, birth date, entry year, draft pick, `known_at`.
- `seasons()`: one row per player-season, the games summed: `t_num`/`t_den` (touch), `s_num`/
  `s_den` (snap), `e_num`/`e_den`, `ppr`, `weeks` (games on the roster), age on 1 September,
  entry year, pick, PPR rank in his position, and mileage: his career passing involvements
  (dropbacks as a passer, targets as a receiver) and rushing involvements (carries) from
  play-by-play, 1999 through this season (`cm_pass`, `cm_rush`), with `pre_pbp` when his career
  began before 1999 (mileage then misses his early seasons).

**Targets are rebuilt from play-by-play** for every season (the exploration's fix: the stats table
has almost no targets in 2003-2008): a pass attempt's receiver id, filled from the game's roster by
team and jersey number where play-by-play gives only the jersey.

The 2025 vault stays closed: nothing here reads a season after `LAST`.
"""

from __future__ import annotations

from collections.abc import Callable

import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.aging import common as K

c = pl.col
INPUTS = {"play": ("pbp",), "player_game": ("roster", "stats", "snaps")}
PBP = [
    "game_id", "play_id", "season", "season_type", "posteam", "pass_attempt", "sack",
    "two_point_attempt", "rush_attempt", "receiver_player_id", "receiver_jersey_number",
    "passer_player_id", "rusher_player_id", "epa", "known_at",
]  # fmt: skip
STATS = [
    "attempts", "sacks_suffered", "carries", "receptions", "passing_yards", "passing_tds",
    "passing_interceptions", "rushing_yards", "rushing_tds", "receiving_yards", "receiving_tds",
    "rushing_fumbles_lost", "receiving_fumbles_lost", "sack_fumbles_lost",
]  # fmt: skip
SNAPS = ["offense_snaps", "offense_pct", "defense_snaps", "defense_pct", "st_snaps", "st_pct"]


def _view(season: int):
    return Gateway(TableSource(seasons=[season])).view(END_OF_TIME, "retrospective", INPUTS)


def _cached(name: str, build: Callable[[], pl.DataFrame], refresh: bool = False) -> pl.DataFrame:
    path = K.cache_dir() / f"{name}.parquet"
    if refresh or not path.exists():
        df = build()
        df.write_parquet(path)
        return df
    return pl.read_parquet(path)


def _plays(view, season: int) -> pl.DataFrame:
    p = view.table("play", seasons=[season])
    p = p.select([x for x in PBP if x in p.columns])
    return p.filter((c("season_type") == "REG") & (c("two_point_attempt").fill_null(0) == 0))


def pass_targets(plays: pl.DataFrame, roster: pl.DataFrame | None) -> pl.DataFrame:
    """Pass attempts (no sacks) with the target's id: play-by-play's, or the game roster's player
    with that team and jersey when play-by-play has none (decision 0056, call 1)."""
    pa = plays.filter((c("pass_attempt") == 1) & (c("sack").fill_null(0) == 0))
    if roster is not None and roster.height:
        jr = (
            roster.select(
                "game_id", posteam="team", rj=c("jersey_number").cast(pl.Int32, strict=False),
                rid_j="gsis_id",
            ).drop_nulls().unique(["game_id", "posteam", "rj"], keep="none")
        )  # fmt: skip
        pa = pa.with_columns(rj=c("receiver_jersey_number").cast(pl.Int32, strict=False)).join(
            jr, on=["game_id", "posteam", "rj"], how="left"
        )
        pa = pa.with_columns(rid=pl.coalesce("receiver_player_id", "rid_j"))
    else:
        pa = pa.with_columns(rid=c("receiver_player_id"))
    return pa.select("game_id", "play_id", "season", "posteam", "rid", "epa")


def _season_games(season: int) -> tuple[pl.DataFrame | None, pl.DataFrame]:
    """(player-game rows or None before 2002, the season's mileage per player)."""
    v = _view(season)
    plays = _plays(v, season)
    roster = None
    if season >= K.FIRST:
        pg = v.table("player_game", seasons=[season])
        reg = plays.select("game_id").unique()
        pg = pg.join(reg, on="game_id", how="semi").unique(["gsis_id", "game_id"])
        roster = pg.select("gsis_id", "game_id", "team", "jersey_number")
    tg = pass_targets(plays, roster)
    drop = plays.filter((c("pass_attempt") == 1) | (c("sack") == 1))
    mil_pass = pl.concat([
        drop.select(gsis_id="passer_player_id"),
        tg.select(gsis_id="rid"),
    ]).drop_nulls().group_by("gsis_id").agg(m_pass=pl.len())  # fmt: skip
    mil_rush = (
        plays.filter(c("rush_attempt") == 1).select(gsis_id="rusher_player_id").drop_nulls()
        .group_by("gsis_id").agg(m_rush=pl.len())
    )  # fmt: skip
    mil = mil_pass.join(mil_rush, on="gsis_id", how="full", coalesce=True).fill_null(0)
    mil = mil.with_columns(season=pl.lit(season, pl.Int32))
    if roster is None:
        return None, mil
    # per player-game efficiency's pieces from play-by-play
    e_pass = drop.group_by(gsis_id="passer_player_id", game_id="game_id").agg(
        pe_num=c("epa").fill_null(0).sum(), pe_den=pl.len()
    )
    e_rush = (
        plays.filter(c("rush_attempt") == 1)
        .group_by(gsis_id="rusher_player_id", game_id="game_id")
        .agg(re_num=c("epa").fill_null(0).sum(), re_den=pl.len())
    )
    e_rec = tg.drop_nulls("rid").group_by(gsis_id="rid", game_id="game_id").agg(
        targets=pl.len(), ce_num=c("epa").fill_null(0).sum()
    )
    # the stats table's own targets are near empty in 2003-2008: play-by-play's replace them
    g = pg.drop("targets", strict=False).with_columns(
        pos=c("position").replace_strict(K.POS, default=None)
    ).filter(c("pos").is_not_null())
    for e in (e_pass, e_rush, e_rec):
        g = g.join(e.drop_nulls("gsis_id"), on=["gsis_id", "game_id"], how="left")
    num = [*STATS, *SNAPS, "pe_num", "pe_den", "re_num", "re_den", "targets", "ce_num"]
    g = g.with_columns([c(x).fill_null(0).cast(pl.Float64) for x in num if x in g.columns])
    team = g.group_by("team", "game_id").agg(
        t_db=(c("attempts") + c("sacks_suffered")).sum(),
        t_car=c("carries").sum(),
        t_tgt=c("targets").sum(),
        t_off=(c("offense_snaps") / c("offense_pct")).filter(c("offense_pct") > 0.5).median(),
        t_def=(c("defense_snaps") / c("defense_pct")).filter(c("defense_pct") > 0.5).median(),
        t_st=(c("st_snaps") / c("st_pct")).filter(c("st_pct") > 0.2).median(),
    )
    g = g.join(team, on=["team", "game_id"], how="left")
    p = c("pos")
    g = g.with_columns(
        t_num=pl.when(p == "QB").then(c("attempts") + c("sacks_suffered"))
        .when(p == "RB").then(c("carries") + c("targets"))
        .when(p.is_in(["WR", "TE"])).then(c("targets")),
        t_den=pl.when(p == "QB").then(c("t_db")).when(p == "RB").then(c("t_car") + c("t_tgt"))
        .when(p.is_in(["WR", "TE"])).then(c("t_tgt")),
        s_num=pl.when(p.is_in(["QB", "RB", "WR", "TE", "OL"])).then(c("offense_snaps"))
        .when(p.is_in(["DL", "LB", "DB"])).then(c("defense_snaps")).otherwise(c("st_snaps")),
        s_den=pl.when(p.is_in(["QB", "RB", "WR", "TE", "OL"])).then(c("t_off").round())
        .when(p.is_in(["DL", "LB", "DB"])).then(c("t_def").round()).otherwise(c("t_st").round()),
        e_num=pl.when(p == "QB").then(c("pe_num")).when(p == "RB").then(c("re_num"))
        .when(p.is_in(["WR", "TE"])).then(c("ce_num")),
        e_den=pl.when(p == "QB").then(c("pe_den")).when(p == "RB").then(c("re_den"))
        .when(p.is_in(["WR", "TE"])).then(c("targets")),
        ppr=c("passing_yards") * 0.04 + c("passing_tds") * 4 - c("passing_interceptions") * 2
        + c("rushing_yards") * 0.1 + c("rushing_tds") * 6 + c("receptions")
        + c("receiving_yards") * 0.1 + c("receiving_tds") * 6
        - 2 * (c("rushing_fumbles_lost") + c("receiving_fumbles_lost") + c("sack_fumbles_lost")),
    )  # fmt: skip
    if season < K.FIRST_SNAP:
        g = g.with_columns(s_num=pl.lit(None, pl.Float64), s_den=pl.lit(None, pl.Float64))
    else:
        # camp bodies: 2016's week-1 roster lists about 780 extra players, nearly all with no snap
        # and no other game. A player-season whose only roster game is week 1, with no snap on
        # his side, is dropped in every snap season (decision 0056, call 3)
        one = g.group_by("gsis_id").agg(
            only1=(c("week").max() == 1) & (pl.len() == 1), sn=c("s_num").sum()
        ).filter(c("only1") & (c("sn") == 0))
        g = g.join(one.select("gsis_id"), on="gsis_id", how="anti")
    g = g.with_columns(season=pl.lit(season, pl.Int32)).select(
        "gsis_id", "game_id", "season", "week", "team", "pos", "t_num", "t_den", "s_num", "s_den",
        "e_num", "e_den", "ppr", "birth_date", "entry_year", "draft_number", "known_at",
    )  # fmt: skip
    return g, mil


def _build() -> tuple[pl.DataFrame, pl.DataFrame]:
    gs, ms = [], []
    for s in range(K.FIRST_PBP, K.LAST + 1):
        g, m = _season_games(s)
        ms.append(m)
        if g is not None:
            gs.append(g)
        print(f"aging data: season {s} read", flush=True)
    return pl.concat(gs, how="diagonal_relaxed"), pl.concat(ms, how="diagonal_relaxed")


def games(refresh: bool = False) -> pl.DataFrame:
    def build() -> pl.DataFrame:
        g, m = _build()
        m.write_parquet(K.cache_dir() / "mileage.parquet")
        return g

    return _cached("games", build, refresh)


def mileage(refresh: bool = False) -> pl.DataFrame:
    games(refresh)
    return _cached("mileage", lambda: _build()[1], False)


def _build_seasons() -> pl.DataFrame:
    g = games()
    s = g.group_by("gsis_id", "season").agg(
        pos=c("pos").mode().sort().first(), team=c("team").mode().sort().first(), weeks=pl.len(),
        t_num=c("t_num").sum(), t_den=c("t_den").sum(),
        s_num=c("s_num").sum(), s_den=c("s_den").sum(),
        e_num=c("e_num").sum(), e_den=c("e_den").sum(), ppr=c("ppr").sum(),
        birth=c("birth_date").drop_nulls().first(), entry=c("entry_year").drop_nulls().first(),
        pick=c("draft_number").drop_nulls().first(), known_at=c("known_at").max(),
    )  # fmt: skip
    s = s.with_columns(
        t_num=pl.when(c("pos").is_in(list(K.SKILL))).then(c("t_num")),
        t_den=pl.when(c("pos").is_in(list(K.SKILL))).then(c("t_den")),
        s_num=pl.when(c("season") >= K.FIRST_SNAP).then(c("s_num")),
        s_den=pl.when(c("season") >= K.FIRST_SNAP).then(c("s_den")),
        age=(pl.date(c("season"), 9, 1) - c("birth")).dt.total_days() / 365.25,
        entry=c("entry").fill_null(c("season").min().over("gsis_id")).cast(pl.Int32),
    )
    s = s.with_columns(rank=c("ppr").rank("ordinal", descending=True).over("pos", "season"))
    m = mileage().sort("gsis_id", "season").with_columns(
        cm_pass=c("m_pass").cum_sum().over("gsis_id"), cm_rush=c("m_rush").cum_sum().over("gsis_id")
    )
    s = s.join(m.select("gsis_id", "season", "cm_pass", "cm_rush"), on=["gsis_id", "season"],
               how="left").sort("gsis_id", "season")  # fmt: skip
    s = s.with_columns(c("cm_pass", "cm_rush").forward_fill().over("gsis_id").fill_null(0))
    return s.with_columns(pre_pbp=c("entry") < K.FIRST_PBP)


def seasons(refresh: bool = False) -> pl.DataFrame:
    return _cached("seasons", _build_seasons, refresh)
