"""RotoGuru DraftKings and FanDuel salaries 2014-2021 joined to nflverse (research only; salaries
never leave `data/`). `table()` has one row per listed QB, RB, WR, TE with a DraftKings salary:
who he is, `played`, the site's points, both salaries, last-8 points, the closing team total and
ECR rank where there is one, and the salary-test projection (`proj`): a walk-forward fit of
DraftKings points on salary, last-8 points and team total, by position, earlier weeks only."""

from __future__ import annotations

import re
import unicodedata

import common as C
import numpy as np
import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
POSITIONS = list(C.POSITIONS)
TEAMS = {
    "gnb": "GB",
    "jac": "JAX",
    "kan": "KC",
    "lar": "LA",
    "lvr": "LV",
    "nor": "NO",
    "nwe": "NE",
    "oak": "LV",
    "sdg": "LAC",
    "sfo": "SF",
    "stl": "LA",
    "tam": "TB",
}
MIN_FIT = 200


def clean(name: str) -> str:
    """ "Smith Jr., Steve" and "Steve Smith" -> "steve smith"."""
    if "," in name:
        last, first = name.split(",", 1)
        name = f"{first} {last}"
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    name = re.sub(r"[^a-z ]", "", name.replace("-", " "))
    return " ".join(w for w in name.split() if w not in ("jr", "sr", "ii", "iii", "iv", "v"))


def nflverse() -> tuple[pl.DataFrame, pl.DataFrame]:
    g = Gateway(TableSource(C.Path(C.MAIN) / "tables", seasons=list(range(2014, 2022))))
    v = g.view(
        END_OF_TIME,
        "in_season",
        {"player_game": ("roster", "stats", "ecr"), "team_game": ("schedule", "pregame")},
    )
    p, t = v.table("player_game"), v.table("team_game")
    p = p.collect() if isinstance(p, pl.LazyFrame) else p
    t = t.collect() if isinstance(t, pl.LazyFrame) else t
    return p, t.filter(c("game_type") == "REG")


def site(name: str) -> pl.DataFrame:
    d = pl.read_parquet(f"{C.MAIN}/raw/rotoguru/{name}.parquet")
    d = d.filter(c("position").is_in(POSITIONS) & (c("salary") > 0))
    team = c("team").str.to_lowercase()
    return d.with_columns(
        team=team.replace_strict(TEAMS, default=team.str.to_uppercase()),
        key=c("name").map_elements(clean, return_dtype=pl.String),
    )


def matched(dk: pl.DataFrame, players: pl.DataFrame) -> pl.DataFrame:
    """Each salary row's nflverse player: same season, week, team and cleaned name; failing that
    the same season, week, team, position, last name and first initial (if only one)."""
    who = players.filter(c("position").is_in(POSITIONS)).select(
        "gsis_id",
        "game_id",
        "season",
        "week",
        "team",
        "position",
        played=c("stats_known_at").is_not_null(),
        key=c("full_name").map_elements(clean, return_dtype=pl.String),
    )
    short = c("key").str.slice(0, 1) + " " + c("key").str.split(" ").list.last()
    exact = who.unique(["season", "week", "team", "key"], keep="none").drop("position")
    got = dk.join(exact, on=["season", "week", "team", "key"], how="left")
    loose = (
        who.with_columns(short=short)
        .unique(["season", "week", "team", "position", "short"], keep="none")
        .drop("key")
    )
    rest = got.filter(c("gsis_id").is_null()).drop("gsis_id", "game_id", "played")
    rest = rest.with_columns(short=short).join(
        loose, on=["season", "week", "team", "position", "short"], how="left"
    )
    got = pl.concat(
        [got.filter(c("gsis_id").is_not_null()), rest.drop("short").select(got.columns)]
    )
    return got.sort("season", "week", "gid")


def last8(d: pl.DataFrame) -> pl.DataFrame:
    """Mean points of the player's previous 8 played games (RotoGuru's id, across seasons)."""
    played = d.filter(c("played")).sort("gid", "season", "week")
    played = played.with_columns(
        last8=c("points").shift(1).rolling_mean(8, min_samples=1).over("gid")
    )
    return d.join(
        played.select("gid", "season", "week", "last8"), on=["gid", "season", "week"], how="left"
    )


def walk_ols(d: pl.DataFrame, cols: list[str], y: str = "points") -> np.ndarray:
    """Least squares by position, each week fit on earlier weeks' played rows; NaN before
    `MIN_FIT` of them."""
    out = np.full(d.height, np.nan)
    week = d["week_id"].to_numpy()
    played = d["played"].to_numpy()
    for pos in POSITIONS:
        at = d["position"].to_numpy() == pos
        x = np.column_stack(
            [np.ones(d.height)] + [d[n].fill_null(0).to_numpy().astype(float) for n in cols]
        )
        target = d[y].to_numpy().astype(float)
        xtx, xty, seen = np.zeros((x.shape[1],) * 2), np.zeros(x.shape[1]), 0
        for step in np.unique(week[at]):
            now = at & (week == step)
            if seen >= MIN_FIT:
                beta = np.linalg.solve(xtx + 1e-6 * np.eye(len(xty)), xty)
                out[now] = x[now] @ beta
            use = now & played
            xtx += x[use].T @ x[use]
            xty += x[use].T @ target[use]
            seen += int(use.sum())
    return out


def table() -> tuple[pl.DataFrame, pl.DataFrame]:
    """(rows, nflverse player_game 2014-2021)."""
    cache = C.INTERIM / "salary.parquet"
    players, teams = nflverse()
    if cache.exists():
        return pl.read_parquet(cache), players
    dk = matched(site("dk"), players).rename({"salary": "salary"})
    fd = site("fd").select("season", "week", "gid", fd="salary").unique(["season", "week", "gid"])
    d = dk.join(fd, on=["season", "week", "gid"], how="left")
    share = d.filter(c("points") != 0)
    print(
        f"salary rows {d.height}; with points {share.height}, matched to nflverse "
        f"{share['gsis_id'].is_not_null().mean():.3%} of them, "
        f"{share.filter(c('salary') >= share['salary'].median())['gsis_id'].is_not_null().mean():.3%}"
        " of the dearer half"
    )
    d = d.filter(c("gsis_id").is_not_null())
    d = last8(d.with_columns(played=c("played").fill_null(False)))
    totals = teams.select(
        "game_id",
        "team",
        team_total=c("total_line") / 2 - c("spread") / 2,
        spread="spread",
        opp="opponent",
    )
    d = d.join(totals, on=["game_id", "team"], how="left")
    ecr = players.select("gsis_id", "game_id", "ecr_rank")
    d = d.join(ecr, on=["gsis_id", "game_id"], how="left")
    d = d.with_columns(
        week_id=c("season") * 100 + c("week"),
        new=c("last8").is_null().cast(pl.Float64),
        ksal=c("salary") / 1000,
    ).sort("week_id", "gid")
    d = d.with_columns(proj=pl.Series(walk_ols(d, ["ksal", "last8", "new", "team_total"])))
    d.write_parquet(cache)
    return d, players
