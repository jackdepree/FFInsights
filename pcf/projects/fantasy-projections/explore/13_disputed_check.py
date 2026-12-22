"""Round 1's I993 ("we lose where the experts disagree most") re-checked: `06_ecr_tests.py` cut
its thirds with `pl.len()`, which counts rows with no ecr_sd (most of rank band 4), so deep
players almost never landed in the top third.

    uv run python projects/fantasy-projections/explore/13_disputed_check.py
"""

import polars as pl

from common import KEYS, compare, fmt, load
from round2 import bar_rows

c = pl.col
f = load("model_frame").with_columns(
    band=pl.when(c("ecr_rank") <= 12).then(1).when(c("ecr_rank") <= 24).then(2)
    .when(c("ecr_rank") <= 36).then(3).otherwise(4))
old = ((c("ecr_sd").rank("ordinal").over("position", "band") - 1) * 3
       // pl.len().over("position", "band"))
new = ((c("ecr_sd").rank("ordinal").over("position", "band") - 1) * 3
       // c("ecr_sd").count().over("position", "band"))
f = f.with_columns(old=pl.when(c("ecr_sd").is_not_null()).then(old),
                   new=pl.when(c("ecr_sd").is_not_null()).then(new))
bar = bar_rows()
for cut in ("old", "new"):
    j = bar.select(*KEYS).join(f.select(*KEYS, "band", t=cut), on=KEYS)
    print(f"\n{cut} thirds: rows by third", j.group_by("t").len().sort("t").to_dicts(),
          "\n  share of each third ranked 37+:",
          j.group_by("t").agg((c("band") == 4).mean().round(2)).sort("t").to_dicts())
    for rung in ("R1", "R2", "R4"):
        d = load("rungs").filter(c("rung") == f"{rung}_half")
        x = d.join(j, on=KEYS)
        print(f"  {rung} vs bar by third: " + "; ".join(
            f"{t + 1}: {fmt(compare(x.filter(c('t') == t), bar))}" for t in (0, 1, 2)))
