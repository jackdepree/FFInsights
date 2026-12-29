# ruff: noqa: E501
"""H335 and H336, run with the original code (retro/batches/n30_*) reading through reader.py.

n30_common's loaders read whole season folders and install the old whole-season seal. Its source is loaded
here with those loaders replaced by the reader, which cuts the new season at Week 16 (decision 0157).
Nothing else in it changes, and the edit fails loudly if the source moves.
"""

from __future__ import annotations

import sys
import types
from pathlib import Path

import reader as R

BATCHES = Path(__file__).resolve().parents[1] / "batches"
sys.path.insert(0, str(BATCHES))
LAST = 2024 if R.MODE == "old" else R.NEW

__all__ = ["h335", "h336"]


def _swap(source: str, old: str, new: str) -> str:
    if source.count(old) != 1:
        raise RuntimeError(f"n30_common moved: {old!r}")
    return source.replace(old, new)


def _common() -> types.ModuleType:
    if "n30_common" in sys.modules:
        return sys.modules["n30_common"]
    s = (BATCHES / "n30_common.py").read_text(encoding="utf-8")
    s = _swap(s, "from pcf.core.seal import seal\n\nseal()\n", "")
    s = _swap(s, "FIRST, LAST = 2016, 2024", f"FIRST, LAST = 2016, {LAST}")
    a, b = s.index('    root = zone("tables") / table / name'), s.index("def team(e: pl.Expr)")
    s = s[:a] + '    return R.table(f"{table}/{name}", cols, first=first)\n\n\n' + s[b:]
    a, b = s.index('        root = zone("raw") / "nflverse" / "weekly_rosters"'), s.index('        sus = sus.filter((c("status") == "SUS")')
    s = s[:a] + '        sus = R.raw("weekly_rosters", ["season", "week", "team", "gsis_id", "status"], first=FIRST)\n' + s[b:]
    m = types.ModuleType("n30_common")
    m.__file__ = str(BATCHES / "n30_common.py")
    m.R = R
    exec(compile(s, m.__file__, "exec"), m.__dict__)
    sys.modules["n30_common"] = m
    return m


def h335(seasons):
    """Change in the chance of a new injury next game per SD of slump, percent of the usual rate (all positions)."""
    _common()
    import n30_h335 as H

    d = H.build().filter(H.c("season").is_in(list(seasons)))
    f = H.Fit(d, [])
    y = d["y"].to_numpy().astype(float)
    b, _ = f.coef(d["z"].to_numpy(), f.res(y))
    return float(100 * b / y.mean()), d.height


def h336(seasons):
    """Play action and screens up, runs and deep throws down, summed (points), good lineman out."""
    _common()
    import n30_h336 as H

    seg = H.Segments(H.game_table(), "good_out", list(seasons), H.SHARES)
    m = seg.per_cluster()
    t = m.sum(0)
    point = t[:, 0] / t[:, 1]
    print(f"   H336 by share: {', '.join(f'{k} {v:+.2f}' for k, v in zip(H.SHARES, point))}", flush=True)
    return float(point @ [H.SIGN[k] for k in H.SHARES]), seg.counts()["out_games"]
