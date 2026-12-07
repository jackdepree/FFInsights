"""qb-talent's inputs, read a season at a time through the gateway and cached (decision 0061, calls 1-4).

- **The live view** (the forecasts): `play.pbp`, `player_game.roster`, `team_game` schedule,
  pregame, result and pace. Everything a forecast reads is known by the row's kickoff: a game's
  plays after the game, the roster and the closing spread before it, last season's pace after it.
- **The retrospective view** (the map only): participation (pressure, time to throw, coverage,
  box), FTN's charting, NGS and PFR. The forecasts never see it.

**A dropback** is nflverse's `qb_dropback == 1`, credited to `id` (scrambles in; kneels and
spikes out), regular season. **EPA over the situation** is EPA less the season's league mean in
its cell (down x distance band x field zone x score state; decision 0055, call 3). **A QB designed
run** is a run (not a dropback, not a kneel) whose rusher has 50+ dropbacks that season, its EPA
over the season's mean for all runs in the same cell.

The 2025 vault stays closed: nothing here reads a season after `LAST`. A live run moves `LAST` to
the live season with `at_moment` (decision 0086), reading only what was known then.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
ID = "qb-talent"
FIRST, LAST = 2006, 2024
SEASONS = tuple(range(FIRST, LAST + 1))
LIVE_INPUTS = {
    "play": ("pbp",),
    "player_game": ("roster",),
    "team_game": ("schedule", "pregame", "result", "pace"),
}
RETRO_INPUTS = {"play": ("participation", "ftn"), "player_game": ("ngs", "pfr")}
RUNNER_DROPBACKS = 50

PBP = ["season", "week", "game_id", "play_id", "season_type", "posteam", "defteam", "id",
       "qb_dropback", "qb_kneel", "qb_spike", "play_type", "rusher_player_id", "down", "ydstogo",
       "yardline_100", "score_differential", "epa", "cpoe", "cp", "complete_pass", "pass_attempt",
       "sack", "qb_scramble", "interception", "air_yards", "yards_after_catch", "xyac_mean_yardage",
       "receiver_player_id", "success", "first_down", "fumble_lost", "pass_touchdown", "shotgun",
       "no_huddle", "qb_hit", "known_at"]  # fmt: skip

_at: datetime = END_OF_TIME  # the moment reads are cut at
_live_cache: Path | None = None
_past: dict[int, tuple] = {}  # finished seasons' plays, read once per live process


@contextlib.contextmanager
def at_moment(moment: datetime, season: int, folder: Path) -> Iterator[None]:
    """Point the pipeline at a live moment: seasons through `season`, only what was known at
    `moment`, cached in `folder` instead of the build's cache."""
    global LAST, SEASONS, _at, _live_cache
    kept = LAST, SEASONS, _at, _live_cache
    LAST, SEASONS, _at, _live_cache = season, tuple(range(FIRST, season + 1)), moment, folder
    try:
        yield
    finally:
        LAST, SEASONS, _at, _live_cache = kept


def cache_dir() -> Path:
    p = _live_cache or get_config().data_dir / "interim" / "qb_talent_build"
    p.mkdir(parents=True, exist_ok=True)
    return p


def view(cadence: str = "in_season", seasons=None):
    inputs = LIVE_INPUTS if cadence == "in_season" else RETRO_INPUTS
    seasons = SEASONS if seasons is None else seasons
    return Gateway(TableSource(seasons=list(seasons))).view(_at, cadence, inputs)


def cells(d: pl.DataFrame, out: str = "epa_x") -> pl.DataFrame:
    """The situation's cell and the play's EPA over its season-cell mean (over the rows given)."""
    d = d.with_columns(
        cell=pl.concat_str(
            c("down").cast(pl.Int8).cast(pl.Utf8),
            pl.when(c("ydstogo") <= 2).then(pl.lit("a")).when(c("ydstogo") <= 6).then(pl.lit("b"))
            .when(c("ydstogo") <= 10).then(pl.lit("c")).otherwise(pl.lit("d")),
            pl.when(c("yardline_100") >= 81).then(pl.lit("o")).when(c("yardline_100") >= 51).then(pl.lit("m"))
            .when(c("yardline_100") >= 21).then(pl.lit("p")).otherwise(pl.lit("r")),
            pl.when(c("score_differential") <= -9).then(pl.lit("t")).when(c("score_differential") >= 9)
            .then(pl.lit("l")).otherwise(pl.lit("e")),
        )
    )  # fmt: skip
    return d.with_columns((c("epa") - c("epa").mean().over("season", "cell")).alias(out))


def _season_plays(season: int) -> tuple[pl.DataFrame, pl.DataFrame]:
    """One season's dropbacks and QB designed runs (live view)."""
    p = view("in_season", [season]).table("play", seasons=[season])
    p = p.select([x for x in PBP if x in p.columns]).filter(
        c("season_type") == "REG", c("down").is_not_null(), c("epa").is_not_null()
    )
    d = p.filter(
        c("qb_dropback") == 1, c("qb_spike").fill_null(0) != 1, c("qb_kneel").fill_null(0) != 1,
        c("id").is_not_null(),
    )  # fmt: skip
    d = cells(d)
    att = (c("pass_attempt") == 1) & (c("sack") == 0) & (c("qb_scramble") == 0)
    for k in ("complete_pass", "interception", "pass_touchdown", "success", "first_down",
              "fumble_lost", "sack", "qb_scramble", "shotgun", "no_huddle", "qb_hit"):  # fmt: skip
        d = d.with_columns(c(k).cast(pl.Float64).fill_null(0.0))
    d = d.with_columns(
        db=pl.lit(1.0),
        att=att.cast(pl.Float64),
        att_air=(att & c("air_yards").is_not_null()).cast(pl.Float64),
        air=pl.when(att).then(c("air_yards")).otherwise(0.0).fill_null(0.0),
        past_sticks=(att & (c("air_yards") >= c("ydstogo"))).cast(pl.Float64).fill_null(0.0),
        deep=(att & (c("air_yards") >= 20)).cast(pl.Float64).fill_null(0.0),
        has_cpoe=c("cpoe").is_not_null().cast(pl.Float64),
        cpoe_n=c("cpoe").fill_null(0.0),
        has_xyac=(att & (c("complete_pass") == 1) & c("xyac_mean_yardage").is_not_null()
                  & c("yards_after_catch").is_not_null()).cast(pl.Float64),  # fmt: skip
    ).with_columns(
        yacoe_n=pl.when(c("has_xyac") == 1).then(c("yards_after_catch") - c("xyac_mean_yardage")).otherwise(0.0),
        cp_resid=pl.when(att & c("cp").is_not_null()).then(c("complete_pass") - c("cp")),
    )  # fmt: skip
    runners = d.group_by("id").agg(ndb=pl.len()).filter(c("ndb") >= RUNNER_DROPBACKS)["id"]
    r = p.filter(c("play_type") == "run", c("qb_dropback").fill_null(0) == 0,
                 c("qb_kneel").fill_null(0) != 1)  # fmt: skip
    r = cells(r, "epa_r")
    team_runs = r.filter(~c("rusher_player_id").is_in(runners.implode())).group_by("season", "posteam").agg(
        t_run_n=pl.len().cast(pl.Float64), t_run_epa=c("epa_r").sum())
    r = r.filter(c("rusher_player_id").is_in(runners.implode()))
    r = r.select("season", "week", "game_id", "play_id", "posteam", "defteam",
                 c("rusher_player_id").alias("id"), "epa", "epa_r", "known_at")  # fmt: skip
    return d, r, team_runs


def build(refresh: bool = False) -> None:
    """Writes dropbacks, QB designed runs, QB games and the team tables to the cache."""
    path = cache_dir() / "dropbacks.parquet"
    if path.exists() and not refresh:
        return
    ds, rs, ts = [], [], []
    for s in SEASONS:
        if _live_cache is None or s >= LAST:
            d, r, t = _season_plays(s)
        else:
            if s not in _past:
                _past[s] = _season_plays(s)
            d, r, t = _past[s]
        ds.append(d)
        rs.append(r)
        ts.append(t)
    pl.concat(ts).write_parquet(cache_dir() / "team_runs.parquet")
    d = pl.concat(ds, how="diagonal_relaxed")
    d.write_parquet(path)
    pl.concat(rs).write_parquet(cache_dir() / "runs.parquet")
    v = view("in_season")
    tg = v.table("team_game").filter(c("game_type") == "REG", c("season").is_between(FIRST, LAST))
    tg.select("game_id", "season", "week", "team", "opponent", "home", "kickoff", "qb_id",
              "spread", "total_line", "margin", "plays", "no_huddle", "pace_oe", "known_at",
              "pregame_known_at", "result_known_at", "pace_known_at").write_parquet(
        cache_dir() / "team_games.parquet")  # fmt: skip
    ro = v.table("player_game").filter(c("season").is_between(FIRST, LAST))
    ro.select("gsis_id", "game_id", "season", "week", "team", "position", "full_name", "known_at").write_parquet(
        cache_dir() / "roster.parquet"
    )


def load(name: str) -> pl.DataFrame:
    build()
    return pl.read_parquet(cache_dir() / f"{name}.parquet")


SUMS = ["db", "epa_x", "att", "att_air", "air", "past_sticks", "deep", "has_cpoe", "cpoe_n",
        "complete_pass", "interception", "pass_touchdown", "sack", "qb_scramble", "has_xyac",
        "yacoe_n", "success", "first_down", "fumble_lost", "shotgun", "no_huddle", "qb_hit"]  # fmt: skip


def qb_games() -> pl.DataFrame:
    """One row per QB game (he had a dropback or a designed run): the sums, his designed runs,
    the kickoff, sorted in time."""
    path = cache_dir() / "qb_games.parquet"
    if path.exists():
        return pl.read_parquet(path)
    d = load("dropbacks")
    g = d.group_by("season", "week", "game_id", "id", "posteam", "defteam").agg(
        *[c(x).sum() for x in SUMS], sq=(c("epa_x") ** 2).sum(), known_at=c("known_at").max()
    )
    r = load("runs").group_by("season", "week", "game_id", "id", "posteam", "defteam").agg(
        run_n=pl.len().cast(pl.Float64), run_epa=c("epa_r").sum(), run_known=c("known_at").max()
    )
    g = g.join(r, on=["season", "week", "game_id", "id", "posteam", "defteam"], how="full", coalesce=True)
    g = g.with_columns(
        [c(x).fill_null(0.0) for x in [*SUMS, "sq", "run_n", "run_epa"]],
        known_at=pl.coalesce("known_at", "run_known"),
    ).drop("run_known")
    k = load("team_games").select("game_id", c("team").alias("posteam"), "kickoff")
    g = g.join(k, on=["game_id", "posteam"], how="left").sort("kickoff", "game_id", "id")
    g.write_parquet(path)
    return g


def qb_seasons(g: pl.DataFrame | None = None) -> pl.DataFrame:
    """One row per QB season: the sums, games, and his main team (most dropbacks)."""
    g = qb_games() if g is None else g
    main = (
        g.group_by("season", "id", "posteam").agg(n=c("db").sum())
        .sort(["n", "posteam"], descending=[True, False]).group_by("season", "id")
        .agg(team=c("posteam").first())
    )  # fmt: skip
    s = g.group_by("season", "id").agg(
        *[c(x).sum() for x in [*SUMS, "sq", "run_n", "run_epa"]],
        n_games=(c("db") > 0).sum(),
    )
    return s.join(main, on=["season", "id"]).sort("season", "id")


def roster() -> pl.DataFrame:
    """The game rosters, each row only if it was known by its game's kickoff (a few rows, 79 of
    them, are added a day after the game; decision 0061, call 33)."""
    k = load("team_games").select("game_id", "team", "kickoff")
    ro = load("roster").join(k, on=["game_id", "team"], how="left")
    return ro.filter(c("kickoff").is_null() | (c("known_at") <= c("kickoff"))).drop("kickoff")


def names() -> pl.DataFrame:
    """id -> his most recent roster name (for the report's sanity lists)."""
    ro = load("roster")
    if "full_name" not in ro.columns:
        return pl.DataFrame({"id": [], "name": []}, schema={"id": pl.Utf8, "name": pl.Utf8})
    return ro.sort("season", "week").group_by("gsis_id").agg(name=c("full_name").last()).rename({"gsis_id": "id"})
