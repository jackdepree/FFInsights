"""H260's rule (BUILD_BETS.md): do in-band measures (R² 0.20-0.80) pay more often? Reads h260.csv
and r2.csv."""

from pathlib import Path

import polars as pl
from scipy.stats import fisher_exact

c = pl.col
HERE = Path(__file__).parent
h = pl.read_csv(HERE / "h260.csv")
r = pl.read_csv(HERE / "r2.csv")
print("r2.csv columns:", r.columns)
for level in ("play", "game"):
    col = [x for x in r.columns if level in x][-1]
    j = h.filter(c("level") == level).join(r, on="outcome", how="left")
    j = j.with_columns(band=c(col).is_between(0.20, 0.80))
    n = {b: (j.filter(c("band") == b)["counts"].sum(), j.filter(c("band") == b).height) for b in (True, False)}
    (a, na), (z, nz) = n[True], n[False]
    p = fisher_exact([[a, na - a], [z, nz - z]], alternative="greater").pvalue
    print(f"{level}: in band {a} of {na} pay, out of band {z} of {nz}; one-sided Fisher p {p:.3f}")
    print("  paying:", j.filter("counts").select("outcome", col, "alone").rows())
