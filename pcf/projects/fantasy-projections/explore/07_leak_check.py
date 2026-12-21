"""A leak check on the frame: scramble every player's box score from a cutoff week on, rebuild,
and require every feature (everything but the outcomes) of rows up to that week to be identical.

Expert histories are read as saved (their own projects check them); this covers the features and
the stat line built here, including the team-points anchor.
"""

from __future__ import annotations

import importlib

import polars as pl

import common
from common import KEYS, load

c = pl.col
CUT_SEASON, CUT_WEEK = 2023, 9


def main():
    fr = importlib.import_module("02_frame")
    ladder = importlib.import_module("03_ladder")
    real = fr.table
    sched = real("team_game/schedule")
    late = sched.filter((c("season") > CUT_SEASON)
                        | ((c("season") == CUT_SEASON) & (c("week") >= CUT_WEEK)))
    late_ids = late["game_id"].unique()

    def scrambled(name, seasons=fr.PAST):
        t = real(name, seasons)
        if name in ("player_game/stats", "team_game/stats", "player_game/snaps"):
            cols = [n for n, d in t.schema.items() if d.is_numeric() and n != "season"]
            hit = c("game_id").is_in(late_ids.implode())
            t = t.with_columns(pl.when(hit).then(c(n) * 3 + 1).otherwise(c(n)).alias(n)
                               for n in cols)
        return t

    fr.table = scrambled
    fr.save = lambda df, name: common.save(df, "frame_scrambled")
    fr.main()
    a = ladder.features(load("frame").with_columns(y=c("y").cast(pl.Float64)))
    b = ladder.features(load("frame_scrambled").with_columns(y=c("y").cast(pl.Float64)))
    upto = c("week_id") <= CUT_SEASON * 100 + CUT_WEEK
    a, b = a.filter(upto).sort(KEYS), b.filter(upto).sort(KEYS)
    outcomes = {"y", "y_ppr", "y_std"} | {n for n in a.columns if n.startswith("a_")}
    def same(n):
        if not a[n].dtype.is_float():
            return a[n].equals(b[n])
        if not a[n].is_null().equals(b[n].is_null()):
            return False
        gap = (a[n] - b[n]).abs().max()  # parallel group sums may differ in the last digits
        return gap is None or gap < 1e-9

    moved = [n for n in a.columns if n not in outcomes and not same(n)]
    print(f"rows {a.height}; feature columns checked {len(a.columns) - len(outcomes)}; "
          f"moved: {moved or 'none'}")
    changed = [n for n in outcomes if not a[n].equals(b[n])]
    print("outcome columns that did move (the scramble took effect):", len(changed))


if __name__ == "__main__":
    main()
