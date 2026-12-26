# ruff: noqa: E501
"""Night batch N28's shared pieces: score a forecast beside today's on the same rows (90% interval
resampling weeks, per season, two windows: 2016-2024 and the earlier seasons)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n4_common as N  # noqa: E402

c = pl.col
OUT = Path(__file__).parent
TEST = (2016, 2024)
ROWS: list[dict] = []


class Rep:
    def __init__(self, name: str):
        self.name, self.lines = name, []

    def __call__(self, s: str = "") -> None:
        print(s, flush=True)
        self.lines.append(s)

    def save(self) -> None:
        (OUT / f"{self.name}.txt").write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def sq(d: pl.DataFrame, col: str) -> np.ndarray:
    return ((d[col] - d["y"]) ** 2).to_numpy()


def windows(d: pl.DataFrame, earlier_from: int):
    return (("2016-2024", d.filter(c("season").is_between(*TEST))),
            (f"earlier {earlier_from}-2015", d.filter(c("season").is_between(earlier_from, 2015))))


def score(R: Rep, idea: str, what: str, d: pl.DataFrame, flag: pl.Expr | None, earlier_from: int) -> dict:
    """`d`: season, week, y, base (today's forecast), new. With `flag`, the flagged rows are the
    primary score and every row is reported beside them."""
    out = {}
    for label, w in windows(d, earlier_from):
        if w.height == 0:
            continue
        f = w if flag is None else w.filter(flag)
        g = N.gain(sq(f, "new"), sq(f, "base"), N.wkey(f))
        ga = N.gain(sq(w, "new"), sq(w, "base"), N.wkey(w))
        per = N.per_season(f, "new", "base")
        R(f"  {what}, {label}: rows {f.height:,}: {N.pct(g[0])} (90% {N.pct(g[1])} to {N.pct(g[2])}); every row {N.pct(ga[0])} ({N.pct(ga[1])} to {N.pct(ga[2])}); seasons [{N.seasons_txt(per)}]")
        out[label.split()[0]] = (g, ga, per)
        for s, v in per.items():
            ROWS.append({"idea": idea, "what": what, "window": label, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2], "all_rows_pct": 100 * ga[0]})
    return out


def shuffle_rows(d: pl.DataFrame, cols: list[str], seed: int, by: str = "season") -> pl.DataFrame:
    """`cols` moved together between rows of the same `by` group."""
    rng = np.random.default_rng(seed)
    key = d[by].to_numpy()
    idx = np.arange(d.height)
    for k in np.unique(key):
        at = np.flatnonzero(key == k)
        idx[at] = rng.permutation(at)
    return d.with_columns([pl.Series(col, d[col].to_numpy()[idx]) for col in cols])


def save_rows(name: str) -> None:
    pl.DataFrame(ROWS).write_csv(OUT / f"{name}_seasons.csv")
