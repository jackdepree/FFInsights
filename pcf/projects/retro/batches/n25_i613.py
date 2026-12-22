"""N25, I613: the package's next-season columns on the pinned history. Pass rule: N25_bets.md.
Reads the main checkout's data (PCF_DATA_DIR), writes only the .txt and .csv beside this script.

    PYTHONPATH=src PCF_DATA_DIR=<main pcf/data> <python> projects/retro/batches/n25_i613.py <out.parquet>
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl
from polars.testing import assert_frame_equal

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n17_common import Out  # noqa: E402

from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import next_range as NR  # noqa: E402
from pcf.experts.voe import values as V  # noqa: E402

c = pl.col
out = Out("n25_i613")
pinned = D.get_config().zone("outputs") / "voe" / NR.PINNED / "history.parquet"
new = pl.read_parquet(sys.argv[1])
old = pl.read_parquet(pinned)
assert_frame_equal(new.select(old.columns), old, check_exact=True)
out(f"old columns ({len(old.columns)}) identical to pinned run {NR.PINNED[:8]} (exact, same row order): yes, {old.height:,} rows")
out(f"rows with next_q10: {new['next_q10'].drop_nulls().len():,}; by job: " + ", ".join(f"{j} {n:,}" for j, n in new.filter(c("next_q10").is_not_null()).group_by("job").len().sort("job").iter_rows()))

d = D.load()
p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
rates = NR.next_rates(NR.raw_tables(p, d["on_field"]), V.points_per_unit(p))
for label, seasons in (("test seasons 2019-2023 (the pass rule)", range(2019, 2024)), ("earlier seasons 2017-2018 (a reading)", (2017, 2018))):
    out(f"\n== {label}")
    for name, lo, hi in (("shipped q10-q90", "q10", "q90"), ("next_q10-next_q90", "next_q10", "next_q90")):
        cov = NR.coverage(new.with_columns(q10=pl.when(c("next_q10").is_null()).then(None).otherwise(c("q10"))), rates, lo, hi, seasons)
        byj = cov.group_by("job").agg(c("inside").mean(), c("width").mean()).sort("job")
        bys = cov.group_by("season").agg(c("inside").mean()).sort("season")
        out(f"  {name}: pooled {cov['inside'].mean():.1%} ({cov.height:,} pairs); by job " + ", ".join(f"{j} {i:.1%}" for j, i, _ in byj.iter_rows()) + "; by season " + ", ".join(f"{s} {v:.1%}" for s, v in bys.iter_rows()))
        out("      mean width: " + ", ".join(f"{j} {w:.4f}" for j, _, w in byj.iter_rows()))
        out.season(f"I613|{name}", {s: 100 * v for s, v in bys.iter_rows()})
out.save()
