"""player-opportunity's QB rushing row (I961; night batches N26 and N27).

A quarterback's carries in a game: his carries a game over his last `WINDOW` played games, pulled
toward the average QB's (by games_n / (games_n + k)), times his chance of a snap, then a line fit
on earlier seasons. `k` is the one of `KS` with the least squared error on those seasons.

Point-in-time: a row's features read games of weeks before his, and season s's `k` and line read
seasons before s. A played game is one with a pass attempt, a sack taken or a carry.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import model as M

c = pl.col
KS, WINDOW = (2, 4, 8, 16), 16


def qb_games(stats: pl.DataFrame) -> pl.DataFrame:
    """The played games of `stats` (quarterbacks' regular-season games with season and week; the
    average QB is taken from them, so pass quarterbacks only): gsis_id,
    game_id, season, week, carries, rushing_yards."""
    chances = sum(c(n).fill_null(0) for n in ("attempts", "sacks_suffered", "carries"))
    return stats.filter(chances > 0).select(
        "gsis_id", "game_id", "season", "week",
        c("carries").fill_null(0), c("rushing_yards").fill_null(0),
    )  # fmt: skip


def _state(rows: pl.DataFrame, games: pl.DataFrame) -> dict[str, np.ndarray]:
    """Per row, over his last `WINDOW` games before the row's week: how many, carries, rushing
    yards, and his mean carries over the last four (the obvious count)."""
    order = games.with_columns(t=c("season") * 100 + c("week")).sort("gsis_id", "t")
    hist = {
        i: (d["t"].to_numpy(), d["carries"].to_numpy().astype(float),
            d["rushing_yards"].to_numpy().astype(float))
        for (i,), d in order.group_by(["gsis_id"], maintain_order=True)
    }  # fmt: skip
    out = {name: np.full(rows.height, np.nan) for name in ("games_n", "car", "yds", "car4")}
    out["games_n"][:] = 0
    for k, (i, season, week) in enumerate(rows.select("gsis_id", "season", "week").iter_rows()):
        if i not in hist:
            continue
        t, car, yds = hist[i]
        hi = int(np.searchsorted(t, season * 100 + week, side="left"))
        if hi:
            lo = max(hi - WINDOW, 0)
            out["games_n"][k] = hi - lo
            out["car"][k], out["yds"][k] = car[lo:hi].sum(), yds[lo:hi].sum()
            out["car4"][k] = car[max(hi - 4, 0) : hi].mean()
    return out


def _pulled(state, games: pl.DataFrame, part_play: np.ndarray, season: int, k: int):
    """(carries, rushing yards, obvious carries), each times his chance of a snap, with the
    average QB taken from games before `season`."""
    past = games.filter(c("season") < season)
    avg_c = float(past["carries"].mean())
    avg_y = float(past["rushing_yards"].sum() / past["carries"].sum())
    n = state["games_n"]
    w = n / (n + k)
    mine = np.nan_to_num(state["car"] / np.maximum(n, 1))
    per_game = np.where(n > 0, w * mine + (1 - w) * avg_c, avg_c)
    with np.errstate(invalid="ignore", divide="ignore"):
        ypc = np.where(
            np.nan_to_num(state["car"]) > 0,
            w * np.nan_to_num(state["yds"] / state["car"]) + (1 - w) * avg_y,
            avg_y,
        )
    obvious = np.where(n > 0, np.nan_to_num(state["car4"]), avg_c)
    return part_play * per_game, part_play * per_game * ypc, part_play * obvious


def rushing_row(
    rows: pl.DataFrame, games: pl.DataFrame, seasons: Sequence[int], first_k: int = 8
) -> pl.DataFrame:
    """For every row of `rows` (gsis_id, game_id, season, week, part_play), in order:

    - `carries`: the row, for rows of `seasons`; null elsewhere;
    - `obvious`: the same line on his last four games' carries (the yardstick it must beat);
    - `raw`: the pulled product before any line (`first_k`, the first of `seasons`' averages),
      for a user who needs a value in a season with no earlier fit;
    - `k`: the pull used.

    `games` is `qb_games`' frame, and must hold the rows' own played games: the line's target is
    a row's carries in `games` (0 if he has none)."""
    season = rows["season"].to_numpy()
    part = rows["part_play"].to_numpy().astype(float)
    actual = (
        rows.select("gsis_id", "game_id")
        .join(games.select("gsis_id", "game_id", "carries"), on=["gsis_id", "game_id"],
              how="left", maintain_order="left")["carries"]
        .fill_null(0)
        .to_numpy()
        .astype(float)
    )  # fmt: skip
    state = _state(rows, games)
    row, obvious, pull = (np.full(rows.height, np.nan) for _ in range(3))

    def line(x: np.ndarray, s: int) -> tuple[np.ndarray, np.ndarray]:
        past, now = season < s, season == s
        b = M.ols(x[past, None], actual[past])
        return np.clip(M.predict(b, x[now, None]), 0, None), M.predict(b, x[past, None])

    for s in seasons:
        past, now = season < s, season == s
        fits = {k: line(_pulled(state, games, part, s, k)[0], s) for k in KS}
        best = min(KS, key=lambda k: float(((fits[k][1] - actual[past]) ** 2).mean()))
        row[now], pull[now] = fits[best][0], best
        obvious[now] = line(_pulled(state, games, part, s, best)[2], s)[0]
    raw = _pulled(state, games, part, min(seasons), first_k)[0]
    return rows.select("gsis_id", "game_id").with_columns(
        carries=pl.Series(row).fill_nan(None),
        obvious=pl.Series(obvious).fill_nan(None),
        raw=pl.Series(raw),
        k=pl.Series(pull).fill_nan(None).cast(pl.Int32),
    )


ROW_K = 8  # the pull of the moment's form (night batch N28)


def moment_row(rows: pl.DataFrame, games: pl.DataFrame, k: int = ROW_K) -> pl.DataFrame:
    """The row as a forecaster builds it at one moment (I1060, night batch N28): `rows` (gsis_id,
    game_id, season, week, part_play) of one season, `games` `qb_games` of that season so far and
    the one before. The pulled product with no line (the forecaster's own weights scale it):
    gsis_id, game_id, carries."""
    if rows.is_empty():
        return rows.select("gsis_id", "game_id", carries=pl.lit(None, pl.Float64))
    season = int(rows["season"].max())
    if games.filter(c("season") < season).is_empty():
        raise ValueError(f"no quarterback games before {season} to take the average from")
    part = rows["part_play"].to_numpy().astype(float)
    carries = _pulled(_state(rows, games), games, part, season, k)[0]
    return rows.select("gsis_id", "game_id").with_columns(carries=pl.Series(carries))
