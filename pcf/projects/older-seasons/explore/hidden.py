"""Step 2 (METHOD.md): hide one named part-timer on a tenth of play-sides (three disjoint tenths),
refill, and see whether he's still put on. python hidden.py run 2013 H 0 ; python hidden.py score"""

from __future__ import annotations

import sys

import common as k
import numpy as np
import polars as pl
from fill import base_grid, featured, fill, log, models

from pcf.experts.participation_live import grid

c = pl.col
FOLDS = 3
B = 1000
PLAY = ["game_id", "play_id", "side"]


def chosen(g: pl.DataFrame, season: int, fold: int) -> pl.DataFrame:
    """One eligible player on each play-side of tenth `fold` (cell keys). The draw is over sorted
    keys, so it doesn't depend on row order."""
    el = g.filter(c("named") & ~c("full")).select(*grid.CELL_KEYS, "group").sort(grid.CELL_KEYS)
    rng = np.random.default_rng([k.SEED, season])
    el = el.with_columns(u=pl.Series(rng.random(el.height)))
    one = el.sort(*PLAY, "u").unique(PLAY, keep="first", maintain_order=True)
    one = one.with_columns(tenth=pl.Series(rng.integers(0, 10, one.height)))
    return one.filter(c("tenth") == fold).drop("u", "tenth")


def hide(g: pl.DataFrame, cells: pl.DataFrame) -> pl.DataFrame:
    h = g.join(cells.select(*grid.CELL_KEYS, hidden=pl.lit(True)), on=grid.CELL_KEYS, how="left")
    h = h.with_columns(named=c("named") & ~c("hidden").fill_null(False)).drop("hidden")
    return h.with_columns(pinned=c("named") | c("full")).sort(*grid.SIDE_KEYS, "gsis_id", "n")


def run(season: int, version: str, fold: int) -> None:
    path = k.OUT / "hidden" / f"{version}_{season}_{fold}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    g = base_grid(season)
    cells = chosen(g, season, fold)
    f = featured(hide(g, cells), season, version)
    ms = models(version)
    out = cells.with_columns(season=pl.lit(season), fold=pl.lit(fold))
    for kind in ("sequence", "share"):
        got = fill(f, ms[kind], likeliest=kind == "sequence")
        cols = [c("best").alias(f"best_{kind}"), c("p").alias(f"p_{kind}")]
        if kind == "sequence":
            cols.append(c("likeliest"))
        out = out.join(got.select(*grid.CELL_KEYS, *cols), on=grid.CELL_KEYS, how="left")
    out.sort(grid.CELL_KEYS).write_parquet(path)
    log(f"hidden {season} {version} fold {fold}")


def score() -> None:
    rng = np.random.default_rng(k.SEED)
    for v in ("H", "N"):
        t = pl.concat(
            [pl.read_parquet(k.OUT / "hidden" / f"{v}_{s}_{f}.parquet")
             for s in (*k.OLD, *k.PRACTICE) for f in range(FOLDS)]
        ).with_columns(era=pl.when(c("season") < 2016).then(pl.lit("old")).otherwise(pl.lit("new")))
        cols = ["best_sequence", "likeliest", "p_sequence", "best_share"]
        print(f"\n=== version {v} ===\nShare of hidden players put back on (%)")
        for r in (
            t.group_by("side", "season")
            .agg(n=pl.len(), *[(100 * c(x).mean()).alias(x) for x in cols])
            .sort("side", "season")
            .iter_rows(named=True)
        ):
            print(f"  {r['side']:8s}{r['season']}  n {r['n']:6d}  " + "  ".join(
                f"{x} {r[x]:.2f}" for x in cols))  # fmt: skip
        print("\nPass rule: |2013-15 - 2016-18| <= 2.0 (best lineup). 95% intervals, games resampled.")
        for side in ("offense", "defense"):
            vals = {}
            for x in cols:
                eras = {}
                for era in ("old", "new"):
                    a = (
                        t.filter((c("side") == side) & (c("era") == era))
                        .group_by("game_id")
                        .agg(h=c(x).cast(pl.Float64).sum(), n=pl.len())
                        .sort("game_id")
                        .select("h", "n")
                        .to_numpy()
                        .astype(float)
                    )
                    i = rng.integers(0, len(a), (B, len(a)))
                    s = a[i].sum(1)
                    eras[era] = (100 * a[:, 0].sum() / a[:, 1].sum(), 100 * s[:, 0] / s[:, 1])
                d = eras["old"][1] - eras["new"][1]
                vals[x] = (eras["old"][0], eras["new"][0], np.quantile(d, [0.025, 0.975]))
            for x, (o, n, q) in vals.items():
                tag = ""
                if x == "best_sequence":
                    tag = " -> PASS" if abs(o - n) <= 2.0 else " -> FAIL"
                print(f"  {side:8s}{x:14s} 2013-15 {o:.2f}  2016-18 {n:.2f}  gap {o - n:+.2f} "
                      f"[{q[0]:+.2f}, {q[1]:+.2f}]{tag}")  # fmt: skip
        print("\nBy position, best lineup: 2013-15 / 2016-18 (n), snap share alone, mix reweighted")
        by = (
            t.group_by("side", "group", "era")
            .agg(n=pl.len(), hit=100 * c("best_sequence").mean(), sh=100 * c("best_share").mean())
            .sort("side", "group", "era")
        )
        rows = {(r["side"], r["group"], r["era"]): r for r in by.iter_rows(named=True)}
        for side in ("offense", "defense"):
            groups = sorted({g for s, g, _ in rows if s == side})
            tot = sum(rows[(side, g, "new")]["n"] for g in groups if (side, g, "new") in rows)
            rw = 0.0
            for g in groups:
                o, n = rows.get((side, g, "old")), rows.get((side, g, "new"))
                if not (o and n):
                    continue
                rw += o["hit"] * n["n"] / tot
                print(f"  {side:8s}{g:6s} {o['hit']:.1f} / {n['hit']:.1f}  ({o['n']} / {n['n']})"
                      f"   snap share {o['sh']:.1f} / {n['sh']:.1f}")  # fmt: skip
            print(f"  {side:8s}2013-15 at 2016-18's position mix: {rw:.2f}")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
    else:
        score()
