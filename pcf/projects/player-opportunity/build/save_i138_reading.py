# ruff: noqa: E501
"""I138's recalibrated chance he plays, saved as a reading for stress tests only (the CEO,
2026-12-01: "We can always keep it and just use it if we want to stress test something ...
But for production, for the build, it should not be."). The shipped chance is participation's.

The same walk-forward logistic as `backlog_players.py` (I138): per status (Questionable,
Doubtful, Out), played on the log odds of participation's chance (the stand-in before its
history), fit on 2016 through the season before; unlisted rows keep participation's chance.
Writes `<interim>/player-opportunity-build/i138_recalibrated_chance.parquet` (2017-2024).

Run from pcf/:  python projects/player-opportunity/build/save_i138_reading.py
"""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F

c = pl.col


def main() -> None:
    d, _ = B.rows()
    x = d.select(*B.KEYS, "season", "played", "report_status", p=c("p_snap").fill_null(c("p_si")).clip(1e-4, 1 - 1e-4))
    x = x.with_columns(status=c("report_status").replace_strict({"Questionable": "Q", "Doubtful": "D", "Out": "O"}, default="none"), lp=(c("p") / (1 - c("p"))).log())
    rec = np.full(x.height, np.nan)
    s, st = x["season"].to_numpy(), x["status"].to_numpy()
    lp, yy, p0 = x.select("lp").to_numpy(), x["played"].to_numpy().astype(int), x["p"].to_numpy()
    for season in range(2017, 2025):
        for k in ("Q", "D", "O"):
            tr, te = (s < season) & (s >= 2016) & (st == k), (s == season) & (st == k)
            if te.sum() == 0:
                continue
            if tr.sum() < 50 or len(np.unique(yy[tr])) < 2:
                rec[te] = p0[te]
                continue
            rec[te] = LogisticRegression(C=1e4, max_iter=2000).fit(lp[tr], yy[tr]).predict_proba(lp[te])[:, 1]
    out = x.with_columns(p_rec=pl.Series(np.where(np.isnan(rec), p0, rec))).filter(c("season").is_between(2017, 2024))
    out = out.select(*B.KEYS, "season", "status", p_participation="p", p_i138="p_rec", use=pl.lit("stress tests only, not production (the CEO, 2026-12-01)"))
    path = F.cache_dir() / "i138_recalibrated_chance.parquet"
    out.write_parquet(path)
    print(f"saved {out.height:,} rows to {path}; listed rows {out.filter(c('status') != 'none').height:,}")


if __name__ == "__main__":
    main()
