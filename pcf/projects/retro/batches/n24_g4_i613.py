"""N24 group 4, I613: VOE's ranges for next season's rate, widths from earlier seasons' misses.
Odds and pass rule: N24_g4_bets.md (committed first). Every season stops at 2024.

Run from pcf/: PYTHONPATH=src <venv python> projects/retro/batches/n24_g4_i613.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n17_common import Out, data_dir, read_to_last  # noqa: E402

from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import ladder as L  # noqa: E402
from pcf.experts.voe import values as V  # noqa: E402
from pcf.experts.voe.run import FLOOR  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
VOE_RUN = "1ac8bb36ae324e7fb24a2ab84b54a9e6"
OFF, DEF = ["qb", "back", "receiver"], ["rush", "run_d"]
JOBS = OFF + DEF
TEST = range(2019, 2024)
out = Out("n24_g4_i613")

d = D.load()
p = read_to_last(D.cache_dir() / "outcomes.parquet")
inp = L.Inputs(p, d["on_field"])
hist = read_to_last(data_dir() / "outputs" / "voe" / VOE_RUN / "history.parquet")
ppu = V.points_per_unit(inp.p)

frames = []
for j in JOBS:
    raw = inp.raw[(False, False) if j in OFF else (False, True)][j]
    nxt = raw.filter(c("n") >= FLOOR[j]).select("gsis_id", season=(c("season") - 1).cast(pl.Int32), rate=c("x") / c("n"))
    h = hist.filter(c("job") == j).join(nxt, on=["gsis_id", "season"])
    if j in DEF:
        h = h.join(ppu[j].with_columns(c("season").cast(pl.Int32)), on="season").with_columns(rate=-c("pts") * c("rate"))
    frames.append(h.select("gsis_id", "season", "chances", "value", "points", "q10", "q90", "rate").with_columns(job=pl.lit(j)))
pairs = pl.concat(frames).with_columns(miss=c("rate") - c("points"))
out(f"{pairs.height:,} player-season pairs, seasons {pairs['season'].min()}-{pairs['season'].max()}")


def ranges(df: pl.DataFrame, rate_col: str = "rate", centre: str = "points", terciles: bool = True, noise=None):
    """The new range per row of test seasons, from earlier seasons' pairs only."""
    res = []
    for s in TEST:
        for j in JOBS:
            tr = df.filter((c("season") < s) & (c("job") == j))
            te = df.filter((c("season") == s) & (c("job") == j))
            if te.is_empty():
                continue
            miss_tr = (tr[rate_col] - tr[centre]).to_numpy()
            if terciles:
                cuts = np.quantile(tr["chances"].to_numpy(), [1 / 3, 2 / 3])
                bt, be = np.searchsorted(cuts, tr["chances"].to_numpy()), np.searchsorted(cuts, te["chances"].to_numpy())
                qs = {b: np.quantile(miss_tr[bt == b], [0.1, 0.9]) for b in range(3)}
                lo = np.array([qs[b][0] for b in be])
                hi = np.array([qs[b][1] for b in be])
            else:
                q = np.quantile(miss_tr, [0.1, 0.9])
                lo, hi = np.full(te.height, q[0]), np.full(te.height, q[1])
            y = te[rate_col].to_numpy()
            ctr = te[centre].to_numpy()
            if noise is not None:
                y = noise(te, ctr, miss_tr, s)
            res.append(pl.DataFrame({"job": j, "season": s, "inside": (y >= ctr + lo) & (y <= ctr + hi), "w": hi - lo}))
    return pl.concat(res)


def report(name: str, r: pl.DataFrame, verdict: bool = False):
    pooled = float(r["inside"].mean())
    byj = {j: float(r.filter(c("job") == j)["inside"].mean()) for j in JOBS}
    bys = {int(s): float(r.filter(c("season") == s)["inside"].mean()) for s in TEST}
    out(f"  {name}: pooled {pooled:.1%} ({r.height:,} pairs); by job " + ", ".join(f"{j} {v:.1%}" for j, v in byj.items()) + "; by season " + ", ".join(f"{s} {v:.1%}" for s, v in bys.items()))
    out(f"      mean width by job: " + ", ".join(f"{j} {float(r.filter(c('job') == j)['w'].mean()):.4f}" for j in JOBS))
    out.season(f"I613|{name}", {s: 100 * v for s, v in bys.items()})
    return pooled, byj


out("\n== the shipped ranges on the same test seasons and pairs")
sh = pairs.filter(c("season").is_in(list(TEST))).with_columns(inside=(c("rate") >= c("q10")) & (c("rate") <= c("q90")), w=c("q90") - c("q10"))
report("shipped q10-q90", sh)

out("\n== the new ranges (widths from earlier seasons' misses; test seasons 2019-2023)")
pooled, byj = report("new, by job and tercile of chances (the verdict)", ranges(pairs))
ok = 0.75 <= pooled <= 0.85 and all(0.70 <= v <= 0.90 for v in byj.values())
out(f"  VERDICT I613: {'passes' if ok else 'does not pass'} (pooled 75-85%: {0.75 <= pooled <= 0.85}; every job 70-90%: {all(0.70 <= v <= 0.90 for v in byj.values())})")
out("\n== readings")
report("per job, no terciles", ranges(pairs, terciles=False))
report("centre on `value` (before shrinking), terciles", ranges(pairs.with_columns(points=c("value"), miss=c("rate") - c("value"))))

out("\n== planted checks (the machinery on a known spread)")
rng = np.random.default_rng(24)


def synth(scale_test: float):
    def f(te, ctr, miss_tr, s):
        return ctr + rng.normal(0, miss_tr.std() * scale_test, len(ctr))
    return f


for scale in (1.0, 2.0):
    r = ranges(pairs, noise=synth(scale))
    out(f"  synthetic next rate = points + normal noise at {scale:.0f}x the earlier misses' sd: pooled {float(r['inside'].mean()):.1%} (expected {'about 80%' if scale == 1 else 'about 48%'})")

# added after the first plant read 73.6% instead of 80%: a normal with the misses' sd is wider in its middle 80% than
# the heavy-tailed misses themselves, so the plant, not the ranges, was off. Plant with the earlier misses resampled.
def resampled(scale_test: float):
    def f(te, ctr, miss_tr, s):
        return ctr + scale_test * rng.choice(miss_tr, len(ctr))
    return f


out("  ADDED AFTER THE FIRST PLANT (the normal plant was the wrong shape for heavy-tailed misses):")
for scale in (1.0, 2.0):
    r = ranges(pairs, noise=resampled(scale))
    out(f"  synthetic next rate = points + earlier misses resampled at {scale:.0f}x: pooled {float(r['inside'].mean()):.1%} (expected {'about 80%' if scale == 1 else 'about 50%'})")
out.save()
