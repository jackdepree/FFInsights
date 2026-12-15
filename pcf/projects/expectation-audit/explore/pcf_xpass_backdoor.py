# ruff: noqa: E501, E731
"""expectation-audit, I876's back door (2026-12-15): pcf_xpass (pace) takes nflverse's wp and vegas_wp as inputs, so it can
inherit their in-sample fit. Per season 2010-2024, log loss on the same plays of pcf_xpass and of a walk-forward refit with
no nflverse model column (the situation, quarter and the spread). If the inherited leak matters, pcf_xpass's edge over the
refit is larger before 2020 (wp in-sample) than after.
Run from pcf/:  uv run python -u projects/expectation-audit/explore/pcf_xpass_backdoor.py > projects/expectation-audit/explore/pcf_xpass_backdoor.txt
"""

from pcf.core.seal import seal

seal()

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl

from leak import TARGETS, fit, load, loss, pred

c = pl.col
T = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/tables/"
P = load()
pace = pl.concat([pl.scan_parquet(f).select("game_id", "play_id", "pcf_xpass").collect() for s in range(1999, 2025) for f in glob.glob(T + f"play/pace/season={s}/*.parquet")]).with_columns(c("play_id").cast(pl.Float64))
nv, y, x, filt, binary, first = TARGETS["xpass"]
D = P.filter(filt & c(nv).is_not_null()).drop_nulls(x).join(pace, on=["game_id", "play_id"], how="inner").filter(c("pcf_xpass").is_not_null())
rows = []
for s in range(2010, 2025):
    te = D.filter(c("season") == s)
    m = fit(D.filter(c("season").is_between(first, s - 1)), x, y, binary, seed=s)
    yy = te[y].to_numpy().astype(float)
    L = dict(pcf=loss(yy, te["pcf_xpass"].to_numpy(), True), nv=loss(yy, te["xpass"].to_numpy(), True), refit=loss(yy, pred(m, te, x, True), True))
    rows.append(dict(season=s, n=te.height, **L, pcf_edge=100 * (1 - L["pcf"] / L["refit"]), nv_edge=100 * (1 - L["nv"] / L["refit"])))
R = pl.DataFrame(rows)
with pl.Config(tbl_rows=20, float_precision=4):
    print(R)
for lab, f in (("2010-2019", c("season") <= 2019), ("2020-2024", c("season") >= 2020)):
    r = R.filter(f)
    print(lab, "pcf_xpass edge over the refit %:", round(r["pcf_edge"].mean(), 3), "| nflverse edge %:", round(r["nv_edge"].mean(), 3))
d = R.filter(c("season") <= 2019)["pcf_edge"].mean() - R.filter(c("season") >= 2020)["pcf_edge"].mean()
rng = np.random.default_rng(1)
pre, post = R.filter(c("season") <= 2019)["pcf_edge"].to_numpy(), R.filter(c("season") >= 2020)["pcf_edge"].to_numpy()
bs = [rng.choice(pre, len(pre)).mean() - rng.choice(post, len(post)).mean() for _ in range(5000)]
print("pcf_xpass edge, before 2020 minus after (points of %):", round(d, 3), "90% (seasons resampled)", np.round(np.percentile(bs, [5, 95]), 3))
