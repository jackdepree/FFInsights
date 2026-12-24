"""Five new fake games from round two's kept simulator (GAMES2.md). Usage: python games2.py"""

# ruff: noqa: E501
from __future__ import annotations

import numpy as np
import polars as pl
from data import HERE
from engine import simulate
from extras import tell
from run2 import calibrate, make_pool, options, parse, season_games, tilts

SPEC = "late=10,decay=0.4,rate=shared:1"
SEASON, SEED = 2024, 20261224


def main() -> None:
    cfg = parse(SPEC)
    games = season_games(SEASON)
    pick = np.sort(np.random.default_rng(SEED).choice(games.height, 5, replace=False))
    cal = calibrate((SPEC, SEASON))
    gap = games["gap"].to_numpy()
    # each side's tilt is taken from the whole season's matchups, then the five are picked out
    t = tilts(cfg, SEASON, cal, gap, 1, cal["lambda"])[pick]
    ev = simulate(make_pool(cfg, SEASON), t, seed=SEED, opts=options(cfg), gap=gap[pick])
    out = ["# Five fake games (round two)", "",
           f"Five {SEASON} matchups drawn at random (seed {SEED}), each played once; none was picked for how it came out. "
           "Home team first. Each play is a real play from 2018-2023 (recent seasons drawn more often) applied to the fake "
           "situation; there are no players, and \"pass, nothing gained\" covers incompletions.", ""]  # fmt: skip
    for i, row in enumerate(games[pick.tolist()].iter_rows(named=True)):
        home, away, g = row["home_team"], row["away_team"], row["gap"]
        fav = home if g >= 0 else away
        out += [f"## Game {i + 1}: {away} at {home} (week {row['week']}; {fav} favoured by {abs(g):.1f} on Elo)"]
        out += tell(ev.filter(pl.col("sim") == i).to_dicts(), home, away) + [""]
    (HERE / "GAMES2.md").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
