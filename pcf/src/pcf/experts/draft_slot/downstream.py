"""The no-noise target's downstream half: next season's rookie rows (decision 0081), opportunities
per team game for drafted RB, WR and TE, with the prior beside draft round against round alone.
Also I531 (the drafting team's vacated opportunities beside draft capital), on the same board.
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.draft_slot import data as D
from pcf.experts.draft_slot import walk as W

c = pl.col
POSITIONS = ("RB", "WR", "TE")
COPIES = 19


def board(frames: D.Frames, prior: pl.DataFrame) -> pl.DataFrame:
    """Rookie rows: opportunities per team game, round, draft capital, the prior's year-one
    forecast, and the vacated opportunities of his team (per team game, departures the contracts
    show before the draft)."""
    view = frames.view()
    drafted, ps = D.picks(view), D.player_seasons(view)
    rows = drafted.filter(c("group").is_in(POSITIONS) & (c("cls") > D.FIRST) & (c("cls") <= D.LAST))
    got = ps.select("gsis_id", cls=c("season"), opps="opps")
    rows = rows.join(got, on=["gsis_id", "cls"], how="left").with_columns(
        y=c("opps").fill_null(0) / D.games_in(c("cls")),
        cap=1 - c("pick").clip(1, 300).cast(pl.Float64).log() / np.log(300),
    )
    vacated = []
    for s in range(D.FIRST + 1, D.LAST + 1):
        v = frames.view(D.draft_moment(view, s))
        last = D.player_seasons(v).filter((c("season") == s - 1) & c("team").is_not_null())
        left = D.gone(v.table("contract"), last).filter(c("gone"))
        vacated.append(
            left.group_by("team").agg(vacated=(c("opps") / D.games_in(c("season"))).sum())
            .with_columns(cls=pl.lit(s, dtype=pl.Int32))
        )  # fmt: skip
    rows = rows.join(pl.concat(vacated), on=["team", "cls"], how="left")
    one = prior.filter((c("k") == 1)).select("cls", "pick", prior="pred")
    rows = rows.join(one, on=["cls", "pick"], how="inner")
    return rows.with_columns(
        c("vacated").fill_null(0.0), key=c("team") + "_" + c("cls").cast(pl.String)
    ).sort("cls", "pick")


def _x(d: pl.DataFrame, cols: tuple[str, ...], rounds: bool) -> np.ndarray:
    parts = [np.ones(d.height)]
    if rounds:
        parts = [(d["round"].to_numpy() == r).astype(float) for r in range(1, 8)]
    parts += [d[col].to_numpy().astype(float) for col in cols]
    return np.column_stack(parts)


def forecast(rows: pl.DataFrame, test: range, cols: tuple[str, ...], rounds: bool) -> np.ndarray:
    """Walk-forward by class and position: least squares on earlier classes, never below 0.
    Returns forecasts in the order of `rows.filter(cls in test)`."""
    want = rows.filter(c("cls").is_in(list(test)))
    out = np.zeros(want.height)
    for s in test:
        for pos in POSITIONS:
            tr = rows.filter((c("cls") < s) & (c("group") == pos))
            i = np.flatnonzero(((want["cls"] == s) & (want["group"] == pos)).to_numpy())
            b = np.linalg.lstsq(_x(tr, cols, rounds), tr["y"].to_numpy(), rcond=None)[0]
            out[i] = np.clip(_x(want[i], cols, rounds) @ b, 0, None)
    return out


def compare(
    rows: pl.DataFrame,
    test: range,
    add: str,
    rounds: bool,
    base: tuple[str, ...],
    seed: int,
    copies: bool = False,
) -> dict:
    """The squared error `add` removes beside `base`, resampling team-seasons."""
    want = rows.filter(c("cls").is_in(list(test)))
    y = want["y"].to_numpy()
    a = (y - forecast(rows, test, base, rounds)) ** 2
    b = (y - forecast(rows, test, (*base, add), rounds)) ** 2
    g, lo, hi = W.gain(a, b, want["key"].to_numpy(), seed)
    per = {
        s: float(1 - b[(want["cls"] == s).to_numpy()].sum() / a[(want["cls"] == s).to_numpy()].sum())
        for s in test
    }
    out = {"gain": g, "lo": lo, "hi": hi, "n": want.height, "by_season": per}
    if copies:
        keys = (rows["group"] + "_" + rows["cls"].cast(pl.String)).to_numpy()
        rng = np.random.default_rng(seed)
        best = -np.inf
        for _ in range(COPIES):
            mixed = D.keys_shuffle(rows[add].to_numpy(), keys, rng)
            sh = rows.with_columns(pl.Series(add, mixed))
            e = (y - forecast(sh, test, (*base, add), rounds)) ** 2
            best = max(best, float(1 - e.sum() / a.sum()))
        out["copies_max"] = best
    return out
