# ruff: noqa: E501, I001
"""Night batch D13 (Opus's dreams: I901, I905, I907): shared frames (D13_opus_bets.md, committed first).
Import first: it calls seal(). Run from pcf/ with PYTHONPATH=src; a worktree has no data folder, so point
PCF_DATA_DIR at the main checkout's `pcf/data` (read only: D12's cached plays are read, never written;
this batch's own caches go to D13_CACHE or `batches/_d13_cache`, which is gitignored by name)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from n17_common import Out  # noqa: E402,F401  (calls seal())
from d12_common import plays_ext  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.experts.coaching_choices import data as D  # noqa: E402
from pcf.experts.coaching_choices import situation as S  # noqa: E402

c = pl.col
LAST = 2024
DRAWS = 2000
SEED = 20261218
COPIES = 19
CACHE = Path(os.environ.get("D13_CACHE", HERE / "_d13_cache"))
CACHE.mkdir(parents=True, exist_ok=True)
DECISIONS = "2f4aaa9eb54740dbbf18842de6ef5631"


def frames() -> tuple[pl.DataFrame, pl.DataFrame]:
    """(pass-or-run calls, go-or-kick fourth downs), each with `p` from the walk-forward situation model
    (earlier seasons only), `unit` = team|head coach and `week`. Fourth downs carry `dv`, `left` (graded
    decisions of coaching-choices' run 2f4aaa9e)."""
    f = CACHE / "frames.parquet"
    if f.exists():
        a = pl.read_parquet(f)
        return a.filter(c("kind") == "pr").drop("kind"), a.filter(c("kind") == "f4").drop("kind")
    p = plays_ext()
    pr, f4 = D.calls(p, D.staff())
    keep = ["game_id", "play_id", "season", "week", "team", "hc", "y", *D.SITUATION, "score_differential", "play_type"]
    pr = S.walk(pr.select([x for x in dict.fromkeys(keep)]), min_prior=3)
    f4 = S.walk(f4.select([x for x in dict.fromkeys(keep)]), min_prior=3)
    dec = pl.read_parquet(get_config().zone("outputs") / "coaching-choices" / DECISIONS / "decisions.parquet").select("game_id", "play_id", "dv", "left", "dv_own", "dv_go", "v_fg", "v_punt", "usual", "share_fg")
    f4 = f4.join(dec, on=["game_id", "play_id"], how="left")
    out = pl.concat([pr.with_columns(kind=pl.lit("pr")), f4.with_columns(kind=pl.lit("f4"))], how="diagonal_relaxed")
    out = out.with_columns(unit=c("team") + "|" + c("hc")).filter(c("season") <= LAST)
    out.write_parquet(f)
    return frames()


def boot_ci(stat, n: int, seed: int = SEED, draws: int = DRAWS, clusters: np.ndarray | None = None):
    """90% interval of `stat(index_array)`, rows (or clusters) resampled."""
    rng = np.random.default_rng(seed)
    if clusters is None:
        vals = [stat(rng.integers(0, n, n)) for _ in range(draws)]
    else:
        u, inv = np.unique(clusters, return_inverse=True)
        members = [np.where(inv == k)[0] for k in range(len(u))]
        vals = []
        for _ in range(draws):
            pick = rng.integers(0, len(u), len(u))
            vals.append(stat(np.concatenate([members[k] for k in pick])))
    v = np.array(vals, dtype=float)
    return float(np.nanquantile(v, 0.05)), float(np.nanquantile(v, 0.95))
