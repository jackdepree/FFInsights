"""Save each consumer's walk-forward forecasts, so a swap can be compared row by row.

    python consumers.py <oq|qb|stab|td|schemes> <label> [copies]

Writes build/pred/<what>_<label>[_<part>].parquet (and .txt where the consumer has a report).
Nothing here saves into another project's folder.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()

OUT = Path(os.environ.get("EA_OUT") or Path(__file__).resolve().parent / "pred")


def write(df: pl.DataFrame, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df.write_parquet(OUT / f"{name}.parquet")
    print(name, df.shape, flush=True)


def oq(label: str, copies: int) -> None:
    from pcf.core import contract
    from pcf.experts.opportunity_quality import run as R
    from pcf.validation import backtest

    cls = contract.find(R.ID, "eff_trees")
    bt = backtest.run(cls(), seasons=list(range(2016, 2025)), refit="season")
    write(bt.history, f"oq_{label}")


def qb(label: str, copies: int) -> None:
    from pcf.experts.qb_talent import data as D
    from pcf.experts.qb_talent import inseason as I
    from pcf.experts.qb_talent import nextseason as N

    D.build(refresh=True)
    (D.cache_dir() / "qb_games.parquet").unlink(missing_ok=True)
    o = I.run_all()
    n = N.ladder(ends=o["ends"])
    p = n["pairs"].select("season", "target", "id", "mover").with_columns(
        y=pl.Series(n["y"]), w=pl.Series(n["w"].astype(float))
    )
    p = p.with_columns([pl.Series(r, n[r]) for r in ("r1", "r2", "r3", "r4", "r5")])
    write(p, f"qb_{label}_season")
    fr = o["frame"]
    for part in ("next", "rest"):
        cols = {
            k: pl.Series(k, v)
            for k, v in o[part].items()
            if isinstance(v, np.ndarray) and v.ndim == 1 and len(v) == fr.height
        }
        write(fr.with_columns(list(cols.values())), f"qb_{label}_{part}")


def stab(label: str, copies: int) -> None:
    from pcf.experts.stabilization import data as D
    from pcf.experts.stabilization import report as R
    from pcf.experts.stabilization import walks as W

    for f in (D.player_games, D.team_games, D.conditions, D.exact):
        f(refresh=True)
    inp = W.Inputs()
    o = R.Out(label)
    res = {
        "next": R.next_season(inp, o, copies),
        "teams_next": R.teams_next(inp, o, copies),
        "in": R.in_season(R.player_units(inp), o, copies),
        "teams_in": R.in_season(R.team_units(inp), o, copies),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"stab_{label}.txt").write_text("\n".join(o.lines) + "\n", encoding="utf-8")
    for part, by in res.items():
        frames = []
        for name, r in by.items():
            f = r["frame"]
            keep = [x for x in f.columns if f[x].dtype.is_numeric() or f[x].dtype == pl.String]
            frames.append(
                f.select(keep).with_columns(
                    measure=pl.lit(name), champ=pl.lit(r["champ"]), shipped=pl.lit(r["shipped"])
                )
            )
        write(pl.concat(frames, how="diagonal_relaxed"), f"stab_{label}_{part}")


TD = [
    "skill_next_volume_trees", "skill_rest_volume+qb_rz", "thrown_next_chances",
    "thrown_rest_volume", "team_next_volume", "team_next_volume+line", "team_rest_volume",
]  # fmt: skip
SCHEMES = ["pass_oe_shrunk", "pass_oe_rung2"]


def harness(project: str, variants: list[str], what: str, label: str) -> None:
    """Each variant's walk-forward history over 2016-2024, refit once a season."""
    from pcf.core import contract
    from pcf.validation import backtest

    for v in variants:
        cls = contract.find(project, v)
        bt = backtest.run(cls(), seasons=list(range(2016, 2025)), refit="season")
        write(bt.history, f"{what}_{label}_{v.replace('+', '-')}")


def td(label: str, copies: int) -> None:
    harness("td-expert", TD, "td", label)


def schemes(label: str, copies: int) -> None:
    harness("schemes-v2", SCHEMES, "schemes", label)


if __name__ == "__main__":
    what, label = sys.argv[1], sys.argv[2]
    copies = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    t = time.time()
    {"oq": oq, "qb": qb, "stab": stab, "td": td, "schemes": schemes}[what](label, copies)
    print(f"done {what} {label} in {time.time() - t:.0f} s", flush=True)
