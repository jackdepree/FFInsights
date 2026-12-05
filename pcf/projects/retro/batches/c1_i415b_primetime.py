# ruff: noqa: E501
"""Batch C1, I415b: prime-time slots beside Elo, 2018-2024.

Read first: pcf/projects/retro/cards/n5/I415.md (the idea, the odds, the prime-time rule and the
models) and pcf/projects/retro/cards/results/I415.md (why it was blocked).

What changes: Elo's saved margin walk (the registry's pinned run under data/outputs/elo/margin/)
covers 2016-2024. So: fit on the walk's seasons before T, test T = 2018 to 2024 (each fit has at
least two seasons). Everything else as card I415: weeks 1-4 games, Model A margin ~ elo, Model B
margin ~ elo + dpt, the gain, a 90% interval by resampling whole seasons (1000 draws, seed 0), and
each season's gain. Seasons stop at 2024.

Odds: unchanged from I415 (15% clear; about +0.2%, 80% between -0.1% and +0.6%).

Pass rule (written before the run): PASS if the gain's 90% interval is above 0.

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/c1_i415b_primetime.py | Out-File -Encoding utf8 projects/retro/batches/c1_i415b_primetime.txt
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl

from pcf.data.gateway import stored_outputs
from pcf.data.tables.store import load

c = pl.col
HERE = Path(__file__).parent
KEYS = ["game_id"]


def prime_time(g: pl.DataFrame) -> pl.DataFrame:
    """Each team's prime-time games per season (Thu/Sun/Mon at 19:00+ ET, weeks 1-9)."""
    g = g.filter(
        c("game_type") == "REG",
        c("week").is_between(1, 9),
        c("weekday").is_in(["Thursday", "Sunday", "Monday"]),
        c("gametime") >= "19:00",
    )
    home = g.select("season", team="home_team").with_columns(n=pl.lit(1))
    away = g.select("season", team="away_team").with_columns(n=pl.lit(1))
    return (
        pl.concat([home, away])
        .group_by("season", "team")
        .agg(pt=c("n").sum())
    )


def fit_ab(train: np.ndarray, test: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    xa = np.column_stack([np.ones(len(train)), train[:, 0]])
    ba, *_ = np.linalg.lstsq(xa, train[:, 2], rcond=None)
    xb = np.column_stack([np.ones(len(train)), train[:, 0], train[:, 1]])
    bb, *_ = np.linalg.lstsq(xb, train[:, 2], rcond=None)
    tea = np.column_stack([np.ones(len(test)), test[:, 0]])
    teb = np.column_stack([np.ones(len(test)), test[:, 0], test[:, 1]])
    return tea @ ba, teb @ bb


def main() -> None:
    g = load("game", parts=["schedule", "result"],
             seasons=list(range(2016, 2024 + 1)))
    g = g.filter(c("game_type") == "REG")
    print(f"games: {g.height:,}", flush=True)
    pt = prime_time(g)
    elo = stored_outputs("elo/margin", 1).select("game_id", elo="mean")
    early = (
        g.filter(c("week").is_between(1, 4))
        .select("game_id", "season", "week", "home_team", "away_team",
                "home_score", "away_score")
        .join(elo, on="game_id", how="inner")
        .join(pt.rename({"team": "home_team", "pt": "pt_h", "season": "s_h"}),
              left_on=["season", "home_team"], right_on=["s_h", "home_team"], how="left")
        .join(pt.rename({"team": "away_team", "pt": "pt_a", "season": "s_a"}),
              left_on=["season", "away_team"], right_on=["s_a", "away_team"], how="left")
        .with_columns(
            margin=c("home_score") - c("away_score"),
            dpt=c("pt_h").fill_null(0) - c("pt_a").fill_null(0),
        )
    )
    print(f"weeks 1-4 rows with elo: {early.height:,}", flush=True)
    preds = []
    for t in range(2018, 2024 + 1):
        tr = (early.filter(c("season") < t).select("elo", "dpt", "margin")
              .to_numpy().astype(float))
        te = (early.filter(c("season") == t).select("elo", "dpt", "margin")
              .to_numpy().astype(float))
        pa, pb = fit_ab(tr, te)
        sa = float(((te[:, 2] - pa) ** 2).sum())
        sb = float(((te[:, 2] - pb) ** 2).sum())
        preds.append(pl.DataFrame({"season": [t] * len(te), "y": te[:, 2],
                                   "pa": pa, "pb": pb}))
        print(f"  fit -> {t} on {sorted(early.filter(c('season') < t)['season'].unique().to_list())}: "
              f"season gain {100 * (sa - sb) / sa:+.3f}% (n={len(te)})", flush=True)
    p = pl.concat(preds)
    y = p["y"].to_numpy()
    ra = (y - p["pa"].to_numpy()) ** 2
    rb = (y - p["pb"].to_numpy()) ** 2
    gain = 100 * (ra.sum() - rb.sum()) / ra.sum()
    rng = np.random.default_rng(0)
    uniq = np.unique(p["season"].to_numpy())
    wnum = np.array([ra[p["season"].to_numpy() == s].sum()
                     - rb[p["season"].to_numpy() == s].sum() for s in uniq])
    wden = np.array([ra[p["season"].to_numpy() == s].sum() for s in uniq])
    draws = rng.multinomial(len(uniq), np.full(len(uniq), 1 / len(uniq)), size=1000)
    gs = 100 * (draws @ wnum) / (draws @ wden)
    lo, hi = float(np.quantile(gs, 0.05)), float(np.quantile(gs, 0.95))
    print(f"gain {gain:+.3f}% ({lo:+.3f} to {hi:+.3f}); test rows {p.height:,}", flush=True)
    seas = []
    for s in range(2018, 2024 + 1):
        q = p.filter(c("season") == s)
        ya = q["y"].to_numpy()
        sra = (ya - q["pa"].to_numpy()) ** 2
        srb = (ya - q["pb"].to_numpy()) ** 2
        seas.append({"season": s, "gain": 100 * (sra.sum() - srb.sum()) / sra.sum(),
                     "n": q.height})
        print(f"  {s}: gain {seas[-1]['gain']:+.3f}% (n={q.height})", flush=True)
    pl.DataFrame(seas).write_csv(HERE / "c1_i415b_primetime_seasons.csv")


if __name__ == "__main__":
    _t0 = datetime.now(UTC)
    main()
    print(f"elapsed {(datetime.now(UTC) - _t0).total_seconds():.0f}s", flush=True)