# ruff: noqa: E501, I001
"""Night batch EA1 (I879, I880, I881): shared pieces. Design calls, odds and pass rules are in
EA1_bets.md (committed first). Run from pcf/ with PYTHONPATH=src, on a data copy in pcf/data."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.config import get_config  # noqa: E402

c = pl.col
HERE = Path(__file__).resolve().parent
AUDIT = HERE.parents[1] / "expectation-audit" / "build"
SEED = get_config().seed


class Out:
    def __init__(self, name: str) -> None:
        self.path = HERE / f"{name}.txt"
        self.lines: list[str] = []
        self.start = datetime.now()

    def __call__(self, text: str = "") -> None:
        print(text, flush=True)
        self.lines.append(text)
        self.path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")

    def done(self) -> None:
        self(f"\n(started {self.start:%H:%M}, ended {datetime.now():%H:%M})")


def pct(x: float) -> str:
    return f"{100 * x:+.2f}%"


def ci(g) -> str:
    return f"{pct(g.share)} (90% {pct(g.lo)} to {pct(g.hi)})"


def planted(board: Y.Board, frame: pl.DataFrame, col: str, rows: pl.DataFrame, beside: tuple, share: float,
            draws: int = 5) -> list[tuple[float, float]]:
    """A shuffled copy of the input, made real: add to the outcome a multiple of it worth `share` of
    the scored rows' crude squared error, then score the copy. Returns (gain, low end) per draw."""
    feats = board.features.join(frame, on=board.keys, how="left").with_columns(c(col).fill_null(0.0))
    crude = board.forecast(beside).join(rows, on=board.keys, how="semi")
    mse = float(((crude["mean"] - crude["y"]) ** 2).mean())
    out = []
    for i in range(draws):
        sh = Y.shuffle_within_weeks(feats, [col], seed=SEED + 100 + i)
        x = sh.join(rows.with_columns(on=pl.lit(1.0)), on=board.keys, how="left")
        z = np.where(x["on"].is_null(), 0.0, x[col].to_numpy())
        inside = x["on"].is_not_null().to_numpy()
        lam = float(np.sqrt(share * mse / np.var(z[inside])))
        add = x.select(*board.keys).with_columns(add=pl.Series(lam * z))
        outcomes = board.outcomes.join(add, on=board.keys, how="left").with_columns(
            y=c("y") + c("add").fill_null(0.0)).drop("add")
        world = Y.Board(board.base, board.features, outcomes, board.steps, board.test)
        base = world.forecast(beside)
        new = world.forecast(beside, extra=[col], feats=sh)
        g = Y.gain(new, base, board.keys, rows, seed=SEED)
        out.append((g.share, g.lo))
    return out
