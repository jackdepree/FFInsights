# ruff: noqa: E501
"""H416's team result, run with the original design (natural-experiments/chains/games.py) on the reader:
first-half run result against second-half first downs a dropback, offense and defense season held.

The original code is imported and only its file loader is replaced, so every row comes through reader.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

import reader as R

CHAINS = Path(__file__).resolve().parents[2] / "natural-experiments" / "chains"
sys.path[:0] = [str(CHAINS), str(CHAINS / "same_drive"), str(CHAINS / "team_runs")]

import common  # noqa: E402
import games  # noqa: E402
import numpy as np  # noqa: E402

__all__ = ["h416"]


def _read(source: str, stem: str, seasons, columns=None):
    """common.read through the reader: one season folder at a time, open rows only."""
    out = []
    rename = {"nflverse_game_id": "game_id"} if source in ("participation", "ftn_charting") else None
    for y in seasons:
        cols = None if columns is None else ["game_id" if (rename and k == "nflverse_game_id") else k for k in columns]
        d = R.read(f"raw/nflverse/{source}/season={y}", cols, rename=rename)
        if rename and columns is not None and "nflverse_game_id" in columns:
            d = d.rename({"game_id": "nflverse_game_id"})
        out.append(d)
    import polars as pl

    return pl.concat(out, how="diagonal_relaxed").to_pandas()


def _charting(seasons):
    """The original asks for 2022-2024; a new season past that is added."""
    years = sorted({*seasons, *[y for y in (R.NEW,) if R.MODE != "old" and y > max(seasons)]})
    return _original_charting(years)


common.read = _read
_original_charting = games.charting
games.charting = _charting


def h416(seasons):
    """Second-half first downs a dropback per SD of first-half run result."""
    games.YEARS = tuple(range(2016, (2024 if R.MODE == "old" else R.NEW) + 1))
    t = games.team_games(games.plays())
    t = t[t.season.isin(list(seasons))].reset_index(drop=True)
    for k, col in (("off", "posteam"), ("def_", "defteam")):
        t[k] = t.groupby(["season", col]).ngroup()
    fe = [t.off.to_numpy(), t.def_.to_numpy()]
    sd1 = games.unit(t.run1.to_numpy(), fe)
    x = np.column_stack([t.run1 / sd1, t.home, t.fd1])
    return float(games.slopes(t.fd2.to_numpy(), x, fe, np.ones(len(t)))[0]), len(t)
