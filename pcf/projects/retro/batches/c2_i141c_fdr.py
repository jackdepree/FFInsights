"""Batch C2, card I141c: Benjamini-Hochberg at 10% across I141a's and I141b's 35 tests (no new runs).

Run from pcf/: <venv python> projects/retro/batches/c2_i141c_fdr.py | Out-File -Encoding utf8 projects/retro/batches/c2_i141c_fdr.txt
Pass rule (written before the run): PASS if at least one test is a discovery and has counts true.
"""

from pathlib import Path

import polars as pl

HERE = Path(__file__).parent
t = pl.concat([pl.read_csv(HERE / f, infer_schema_length=0) for f in ("c2_i141a_offense_tests.csv", "c2_i141b_defense_tests.csv")])
n0 = t.height
t = t.filter(pl.col("p").is_not_null() & (pl.col("p") != "")).with_columns(
    [pl.col(x).cast(pl.Float64) for x in ("gain", "lo", "hi", "copies_max", "p")])
m = t.height
t = t.sort("p").with_columns(rank=pl.int_range(1, m + 1), bh=0.10 * pl.int_range(1, m + 1) / m)
ok = t.filter(pl.col("p") <= pl.col("bh"))
k = int(ok["rank"].max()) if ok.height else 0
t = t.with_columns(discovery=pl.col("rank") <= k)
print(f"tests {m} (skipped {n0 - m}); the smallest p 19 copies can give is 0.05; BH's first threshold is {0.10 / m:.4f}")
for r in t.iter_rows(named=True):
    print(f"{r['card']:6} {r['measure']:22} {r['board']:11} gain {100 * r['gain']:+.3f}% ({100 * r['lo']:+.3f}% to {100 * r['hi']:+.3f}%) "
          f"copies' max {100 * r['copies_max']:+.3f}% p {r['p']:.2f} counts {r['counts']} discovery {'yes' if r['discovery'] else 'no'}")
d = t.filter(pl.col("discovery") & (pl.col("counts").str.to_lowercase() == "true"))
print(f"discoveries: {k}; discoveries that count: {d.height}")
print("PASS RULE:", "PASS" if d.height else "FAIL")
