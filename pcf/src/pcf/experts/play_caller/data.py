"""Scored calls, unit-season values and the two men's histories (decision 0102, rewritten as
package code).

Plays come through the gateway, viewed on `AT` (after the 2024 season, before 2025's games), one
season at a time so memory stays low. The staff table is retrospective prose
(`interim/coordinators`), read as coaching-choices reads it. Every call measure is scored against a
league situation model fit on earlier seasons only."""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

from pcf.data.gateway import Gateway, TableSource
from pcf.experts.coaching_choices import data as CD
from pcf.experts.coaching_choices import situation as S

c = pl.col
AT = datetime(2025, 3, 1, tzinfo=UTC)  # the 2025 vault stays closed
FIRST, LAST = 1999, 2024
SIT = CD.SITUATION
INPUTS = {"play": ("pbp", "participation")}
COLUMNS = sorted(set(SIT) | {
    "game_id", "play_id", "season", "week", "season_type", "game_date", "posteam", "defteam",
    "home_team", "home_coach", "away_coach", "play_type", "pass", "rush", "qb_kneel", "qb_spike",
    "two_point_attempt", "shotgun", "no_huddle", "defenders_in_box", "number_of_pass_rushers",
})  # fmt: skip
# measure -> (source measure, unit column, is it the readability surprise)
MEASURES = {
    "off": {
        "proe": ("proe", "team", False),
        "read": ("proe", "team", True),
        "shotgun": ("shotgun", "team", False),
        "nohuddle": ("nohuddle", "team", False),
        "goe": ("goe", "team", False),
    },
    "def": {
        "blitz": ("blitz", "dteam", False),
        "box": ("box", "dteam", False),
        "faced_proe": ("proe", "dteam", False),
    },
}
COORD = {"off": "oc", "def": "dc"}
UNITS = ("off", "def")
MIN_PLAYS = {"goe": 15, "blitz": 60, "box": 60}
MIN_PLAYS_DEFAULT = 100
REL_CLIP = (0.1, 0.7)  # decision 0102, call 3
REL_PAIRS_MIN = 20  # fewer season pairs than this and the repeat is taken as REL_DEFAULT
REL_DEFAULT = 0.4


def load_plays(seasons=range(FIRST, LAST + 1)) -> pl.DataFrame:
    """Regular-season plays with a win chance, franchises mapped and both head coaches named."""
    parts = []
    for s in seasons:
        view = Gateway(TableSource(seasons=[s])).view(AT, "retrospective", INPUTS)
        p = view.table("play", seasons=[s]).filter(c("season_type") == "REG")
        parts.append(p.select([x for x in COLUMNS if x in p.columns]))
    p = pl.concat(parts, how="diagonal_relaxed")
    home = c("posteam") == c("home_team")
    return (
        p.with_columns(c("down").fill_null(0))
        .with_columns(c(SIT).cast(pl.Float64), c("season").cast(pl.Int64))
        .filter(c("wp").is_not_null() & c("wp").is_not_nan())
        .filter(c("two_point_attempt").fill_null(0) == 0)
        .with_columns(
            team=c("posteam").replace(CD.FRANCHISE),
            dteam=c("defteam").replace(CD.FRANCHISE),
            hc_off=pl.when(home).then("home_coach").otherwise("away_coach"),
            hc_def=pl.when(home).then("away_coach").otherwise("home_coach"),
        )
        .with_columns(c("hc_off", "hc_def").map_elements(CD.person, return_dtype=pl.String))
        .sort("season", "game_id", "play_id")
    )


def measure_frames(p: pl.DataFrame) -> dict[str, tuple[pl.DataFrame, int, bool]]:
    """measure -> (plays with `y`, first season, is `y` a count)."""
    scrim = p.filter(
        c("down").is_between(1, 3)
        & c("play_type").is_in(["pass", "run"])
        & ((c("pass") == 1) | (c("rush") == 1))
        & (c("qb_kneel").fill_null(0) == 0)
        & (c("qb_spike").fill_null(0) == 0)
    )
    neutral = scrim.filter(c("wp").is_between(0.2, 0.8) & (c("half_seconds_remaining") > 120))
    f4 = p.filter((c("down") == 4) & c("play_type").is_in(["pass", "run", "punt", "field_goal"]))
    drop = neutral.filter((c("pass") == 1) & c("number_of_pass_rushers").is_not_null())
    box = neutral.filter(c("defenders_in_box").is_not_null() & (c("defenders_in_box") > 0))
    y = lambda e: e.cast(pl.Float64)  # noqa: E731
    return {
        "proe": (neutral.with_columns(y=y(c("pass") == 1)), 1999, False),
        "shotgun": (neutral.with_columns(y=y(c("shotgun"))), 2006, False),
        "nohuddle": (neutral.with_columns(y=y(c("no_huddle"))), 2006, False),
        "goe": (f4.with_columns(y=y(c("play_type").is_in(["pass", "run"]))), 1999, False),
        "blitz": (drop.with_columns(y=y(c("number_of_pass_rushers") >= 5)), 2016, False),
        "box": (box.with_columns(y=y(c("defenders_in_box"))), 2016, True),
    }


def walk_chances(df: pl.DataFrame, first: int, count: bool, seed: int = 0) -> pl.DataFrame:
    """(game_id, play_id, p): each season's chance from the model fit on up to 4 seasons before."""
    d = df.filter((c("season") >= first) & c("y").is_not_null())
    have = sorted(d["season"].unique().to_list())
    out = []
    for s in have:
        train = [t for t in have if t < s][-S.MAX_PRIOR :]
        if not train:
            continue
        t, v = d.filter(c("season").is_in(train)), d.filter(c("season") == s)
        cls = HistGradientBoostingRegressor if count else HistGradientBoostingClassifier
        m = cls(**dict(S.TREES, random_state=seed)).fit(t.select(SIT).to_numpy(), t["y"].to_numpy())
        x = v.select(SIT).to_numpy()
        p = m.predict(x) if count else np.clip(m.predict_proba(x)[:, 1], 1e-4, 1 - 1e-4)
        out.append(v.select("game_id", "play_id").with_columns(pl.Series("p", p)))
    return pl.concat(out)


def scored(p: pl.DataFrame) -> pl.DataFrame:
    """Long: one row per play per measure with `y`, `p`, the teams and head coaches."""
    out = []
    for name, (df, first, count) in measure_frames(p).items():
        d = df.join(walk_chances(df, first, count), on=["game_id", "play_id"], how="inner")
        out.append(
            d.select("game_id", "season", "week", "game_date", "team", "dteam", "hc_off",
                     "hc_def", "y", "p").with_columns(measure=pl.lit(name))
        )  # fmt: skip
    return pl.concat(out)


def game_coaches(p: pl.DataFrame) -> pl.DataFrame:
    """(team, season, game_id, week, game_date, hc): each team's games with its head coach."""
    a = p.select(team="team", season="season", game_id="game_id", week="week",
                 game_date="game_date", hc="hc_off")  # fmt: skip
    b = p.select(team="dteam", season="season", game_id="game_id", week="week",
                 game_date="game_date", hc="hc_def")  # fmt: skip
    return (
        pl.concat([a, b]).unique(["team", "season", "game_id"], keep="first")
        .sort("team", "season", "week")
    )  # fmt: skip


def staff_table(games: pl.DataFrame, coords: pl.DataFrame) -> pl.DataFrame:
    """Team-season: opening head coach, how many head coaches, and the coordinators (null where
    the role changed mid-season or the season predates the staff table). `coords` is the
    coordinators table."""
    key = lambda x: c(x).map_elements(CD.person, return_dtype=pl.String)  # noqa: E731
    g = (
        games.filter(c("team").is_not_null())  # plays with no team in possession
        .group_by("team", "season")
        .agg(hc=c("hc").first(), n_hc=c("hc").n_unique())
    )
    t = coords.filter(c("season") <= LAST).select(
        "team",
        c("season").cast(pl.Int64),
        oc=pl.when(~c("oc_changed")).then(key("oc_open")),
        dc=pl.when(~c("dc_changed")).then(key("dc_open")),
        oc_changed="oc_changed",
        dc_changed="dc_changed",
    )
    return (
        g.join(t, on=["team", "season"], how="left")
        .with_columns(c("oc_changed", "dc_changed").fill_null(False))
        .sort("team", "season")
    )


def past_jobs(coords: pl.DataFrame) -> dict[str, list[tuple[int, str]]]:
    """Coach -> his coordinator jobs (season, "off" or "def") in the staff table."""
    out: dict[str, list[tuple[int, str]]] = {}
    for r in coords.to_dicts():
        for side, cols in (("off", ("oc", "oc_final")), ("def", ("dc", "dc_final"))):
            text = " ; ".join(r[x] or "" for x in cols).replace(" and ", ";")
            for name in {CD.person(n) for n in text.split(";")} - {None}:
                out.setdefault(name, []).append((int(r["season"]), side))
    return out


def side_of(name: str, first_hc: dict[str, int], jobs: dict) -> str | None:
    """H263's past-jobs rule: the side of his last coordinator job before his first head-coach
    season; None when there is none, or both sides in that season."""
    got = [(s, side) for s, side in jobs.get(name, []) if s < first_hc.get(name, 9999)]
    if not got:
        return None
    last = max(s for s, _ in got)
    sides = {side for s, side in got if s == last}
    return sides.pop() if len(sides) == 1 else None


def unit_values(plays: pl.DataFrame, unit: str, min_part: float = 1.0) -> pl.DataFrame:
    """(team, season, measure, v, n): the unit's calls over the situation's chance. `min_part`
    scales the minimum plays, for a stretch of a season."""
    out = []
    for name, (src, col, surprise) in MEASURES[unit].items():
        d = plays.filter(c("measure") == src).with_columns(key=c(col) + "|0")
        if surprise:
            prof = S.profile(d, "key")
            v = prof.select(key=c("unit"), season="season", v=c("surprise"), n=c("n"))
        else:
            v = d.group_by("key", "season").agg(v=(c("y") - c("p")).mean(), n=pl.len())
        v = v.filter(c("n") >= min_part * MIN_PLAYS.get(src, MIN_PLAYS_DEFAULT))
        out.append(
            v.select(
                team=c("key").str.split("|").list.get(0),
                season=c("season").cast(pl.Int64),
                measure=pl.lit(name),
                v="v",
                n=c("n").cast(pl.Int64),
            )
        )
    return pl.concat(out).sort("measure", "season", "team")


def standardise(values: pl.DataFrame) -> pl.DataFrame:
    """Each value as a z against that season's teams (the league's level removed)."""
    over = ["season", "measure"]
    return values.with_columns(z=(c("v") - c("v").mean().over(over)) / c("v").std().over(over))


def z_table(plays: pl.DataFrame, unit: str) -> dict[tuple[str, int], np.ndarray]:
    """(team, season) -> z per measure of the unit (NaN where missing)."""
    ms = list(MEASURES[unit])
    z = standardise(unit_values(plays, unit))
    out: dict[tuple[str, int], np.ndarray] = {}
    for team, season, m, val in z.select("team", "season", "measure", "z").iter_rows():
        a = out.setdefault((team, season), np.full(len(ms), np.nan))
        a[ms.index(m)] = np.nan if val is None else val
    return out


def repeat(z: dict, k: int, before: int | None = None) -> np.ndarray:
    """Each measure's season-to-season correlation over seasons before `before`, clipped."""
    out = np.full(k, REL_DEFAULT)
    for i in range(k):
        pairs = [
            (v[i], z[(t, s + 1)][i])
            for (t, s), v in z.items()
            if (t, s + 1) in z and (before is None or s + 1 < before)
        ]
        a = np.array(pairs, float).reshape(-1, 2)
        a = a[~np.isnan(a).any(1)]
        if len(a) >= REL_PAIRS_MIN:
            out[i] = np.clip(np.corrcoef(a[:, 0], a[:, 1])[0, 1], *REL_CLIP)
    return out
