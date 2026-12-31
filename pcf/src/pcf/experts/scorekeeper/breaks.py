"""The recorder-break table (H198's rule, read with a tight control).

A column **jumps** in a season when its league rate moves by more than the spread of its other
seasons' changes and the change's own 90% interval (games resampled) excludes 0. Each second
reader is then read the same way:

- **tight** when its interval's half-width, relative to its rate, is under half the column's
  relative change (a loose control can't rule anything out);
- **moved** when its interval excludes 0.

A reader must be a rate well above 0: a relative change of an average near 0 (EPA) means
nothing, so pass outcomes are read with the share of dropbacks with EPA above 0.

Verdict, from the column's tight readers: `recorder` when none moved; `recorder, flagged` when one
moved by under a third of the column's relative change (too small to explain it); `football` when
one moved more; `unclear (loose controls)` when no reader is tight.
"""

from __future__ import annotations

import numpy as np
import polars as pl

c = pl.col
DRAWS = 1000
TIGHT = 0.5
SMALL = 1 / 3
READERS = {
    "pass_middle": ["o_success"],
    "pass_deep": ["ngs_air_yards", "o_incomplete"],
    "air_yards": ["ngs_air_yards", "o_incomplete"],
    "yac": ["o_success"],
    "run_middle": ["o_ypc"],
    "run_end": ["o_ypc"],
    "tfl_run": ["o_neg_run"],
    "assisted": ["o_ypc"],
    "qb_hit": ["pfr_hit", "o_sack"],
    "pd_inc": ["o_incomplete"],
    "rec_named_inc": ["o_incomplete"],
    "ttt": ["ngs_ttt", "o_sack"],
    "pressure": ["pfr_pressure", "o_sack"],
    "man": ["o_success"],
    "box": ["o_ypc"],
}


SCHEMA = {
    "column": pl.String, "season": pl.Int64, "rate_before": pl.Float64, "rate_after": pl.Float64,
    "change": pl.Float64, "relative": pl.Float64, "lo": pl.Float64, "hi": pl.Float64,
    "known_then": pl.Boolean, "readers": pl.String, "verdict": pl.String,
}  # fmt: skip


def _games(cells: pl.DataFrame, name: str) -> dict[int, tuple[np.ndarray, np.ndarray]]:
    g = (
        cells.filter(c("column") == name, ~c("neutral"))
        .group_by("season", "game_id")
        .agg(s=c("s").sum(), n=c("n").sum())
        .sort("season", "game_id")
    )
    return {
        int(k[0]): (v["s"].to_numpy().astype(float), v["n"].to_numpy().astype(float))
        for k, v in g.group_by(["season"], maintain_order=True)
    }


def change(games: dict, season: int, rng) -> tuple[float, float, float, float] | None:
    """The rate's change into `season`: (change, low, high, last season's rate)."""
    if season - 1 not in games or season not in games:
        return None
    (sa, na), (sz, nz) = games[season - 1], games[season]
    base = sa.sum() / na.sum()
    est = sz.sum() / nz.sum() - base
    i = rng.integers(0, len(sa), (DRAWS, len(sa)))
    j = rng.integers(0, len(sz), (DRAWS, len(sz)))
    bs = sz[j].sum(1) / nz[j].sum(1) - sa[i].sum(1) / na[i].sum(1)
    lo, hi = np.quantile(bs, [0.05, 0.95])
    return float(est), float(lo), float(hi), float(base)


def verdict(rel: float, readers: list[dict]) -> str:
    tight = [r for r in readers if r["tight"]]
    if not tight:
        return "unclear (loose controls)"
    moved = [r for r in tight if r["moved"]]
    if not moved:
        return "recorder"
    if all(abs(r["rel"]) < SMALL * abs(rel) for r in moved):
        return "recorder, flagged"
    return "football"


def table(cells: pl.DataFrame, seed: int = 0) -> pl.DataFrame:
    """One row per jump: column, season, change, its readers and the verdict. `known_then` says
    whether it was also a jump against only the changes before it."""
    rng = np.random.default_rng(seed)
    rows = []
    for name, readers in READERS.items():
        games = _games(cells, name)
        seasons = sorted(games)
        rate = {s: games[s][0].sum() / games[s][1].sum() for s in seasons}
        ch = {s: rate[s] - rate[s - 1] for s in seasons if s - 1 in rate}
        reader_games = {r: _games(cells, r) for r in readers}
        for y, d in ch.items():
            others = [v for k, v in ch.items() if k != y]
            if len(others) < 3 or abs(d) <= np.std(others):
                continue
            est, lo, hi, base = change(games, y, rng)
            if lo <= 0 <= hi:
                continue
            rel = est / abs(base)
            reads = []
            for rname, g in reader_games.items():
                got = change(g, y, rng)
                if got is None:
                    continue
                e2, l2, h2, b2 = got
                scale = abs(b2) if abs(b2) > 1e-9 else 1.0
                reads.append(
                    {
                        "reader": rname,
                        "change": e2,
                        "lo": l2,
                        "hi": h2,
                        "rel": e2 / scale,
                        "tight": bool((h2 - l2) / 2 / scale < TIGHT * abs(rel)),
                        "moved": bool(not l2 <= 0 <= h2),
                    }
                )
            before = [v for k, v in ch.items() if k < y]
            rows.append(
                {
                    "column": name,
                    "season": y,
                    "rate_before": float(base),
                    "rate_after": float(base + est),
                    "change": est,
                    "relative": rel,
                    "lo": lo,
                    "hi": hi,
                    "known_then": bool(len(before) >= 2 and abs(d) > np.std(before)),
                    "readers": "; ".join(
                        f"{r['reader']} {100 * r['rel']:+.1f}%"
                        f"{' moved' if r['moved'] else ' still'}{'' if r['tight'] else ' (loose)'}"
                        for r in reads
                    ),
                    "verdict": verdict(rel, reads),
                }
            )
    return pl.DataFrame(rows, schema=SCHEMA).sort("column", "season")
