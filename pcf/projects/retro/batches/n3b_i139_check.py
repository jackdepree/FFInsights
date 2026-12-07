"""N3b, I139 check: does today's code, on the saved (unchanged) features, give the saved old walk?
If so, the gain comes from the re-read codes and not from drift in code or data.

Run from pcf/ after n3b_i139.py.
"""

from pcf.core.seal import seal

seal()

import polars as pl

from pcf.data.gateway import Gateway, TableSource
from pcf.experts.availability import checks as K
from pcf.experts.availability import experts as X
from pcf.validation import backtest, scores

c = pl.col
KEYS = ["gsis_id", "game_id"]
open_ = c("game_id").str.slice(0, 4).cast(pl.Int32) <= 2024
gw = Gateway(TableSource(seasons=list(range(2012, 2025))))
every = backtest.steps(gw.calendar, "in_season", range(2016, 2025), "saturday")
for family in ("next3", "rest"):
    f = pl.scan_parquet(K.cache_dir() / family / "features.parquet").filter(open_).collect()
    t = pl.scan_parquet(K.cache_dir() / family / "targets.parquet").filter(open_).collect()
    n = c("left") if family == "rest" else pl.min_horizontal(c("left"), pl.lit(3.0))
    expert = X.VARIANTS[f"{family}_chain"]()
    pred = backtest.walk(expert, f.with_columns(n_window=n), t, every,
                         [s.index for s in every if s.season >= 2020], "season", backtest.HALF_LIFE)
    hist = scores.row_losses(backtest.standard(expert, pred).join(t.select(*KEYS, "y"), on=KEYS),
                             expert.kind).filter(c("y").is_not_null())
    old = pl.scan_parquet(K.cache_dir() / f"hist_{family}_chain.parquet").filter(open_).collect()
    j = hist.select(*KEYS, a="loss", am="mean").join(old.select(*KEYS, b="loss", bm="mean"), on=KEYS)
    print(f"{family}: {j.height:,} rows; re-walk against saved: total loss differs by "
          f"{100 * (j['a'].sum() / j['b'].sum() - 1):+.4f}%, largest forecast gap {(j['am'] - j['bm']).abs().max():.5f}")
    new = pl.read_parquet(K.cache_dir() / "n3b_i139_features.parquet")
    both = f.filter(c("step_season") >= 2020).join(new, on=KEYS, suffix="_n")
    for col in ("state", "dur", "last_week", "age", "reserve"):
        if col in f.columns:
            diff = both.filter(c(col).ne_missing(c(col + "_n")))
            by = diff.group_by("step_season").len().sort("step_season").rows()
            print(f"    rows with a different `{col}`, by season: {by}")
