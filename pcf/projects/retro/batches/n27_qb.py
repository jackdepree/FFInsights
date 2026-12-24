# ruff: noqa: E501, I001
"""N27 part A, item 4: the QB rushing row from the package against N26's (I961), then its carries as
an input of the published QB rushing yards forecast (I1060). Rules: N27_A_bets.md. Reads this
checkout's data copy; writes only the .txt and .csv beside this script.

    PYTHONPATH=src PCF_DATA_DIR=<this checkout>/pcf/data <python> projects/retro/batches/n27_qb.py
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import polars as pl

import n26_common as N  # seals the vault
from pcf.baselines.crude import yardstick as Y
from pcf.composites.player_opportunity import model as M
from pcf.composites.player_opportunity import qb
from pcf.data.gateway import Gateway
from pcf.validation import backtest

c = pl.col
# N26's own code up to its row, run as it was (nothing of it is saved from here)
source = (Path(__file__).parent / "n26_i961.py").read_text(encoding="utf-8")
old: dict = {"__name__": "n26_row"}
exec(compile(source[: source.index("# ====================================================================== I710")], "n26_i961", "exec"), old)

out = N.Out("n27_qb")
out(f"== N27 part A, item 4. Started {N.now()}")
rows, board, seeds_all = old["rows"], old["board"], (1, 2, 3, 4, 5)
TEST, EARLY, WALK = old["TEST"], old["EARLY"], old["WALK"]
season, week, yds, car = (rows[n].to_numpy().astype(float) for n in ("season", "week", "yards", "carries"))
cluster = season * 100 + week

# ---- the wiring: the package's row against N26's
games = qb.qb_games(old["st"])
row = qb.rushing_row(rows.select("gsis_id", "game_id", c("season").cast(pl.Int32), "week", "part_play"), games, WALK)
mine = row["carries"].to_numpy()
both = np.isfinite(old["row_c"])
out("\n== I961: the package's row against N26's")
out(f"  rows with a value: package {row['carries'].drop_nulls().len():,}, N26 {int(both.sum()):,} of {rows.height:,}; largest difference {np.nanmax(np.abs(mine - old['row_c'])):.2e} carries; obvious count's {np.nanmax(np.abs(row['obvious'].to_numpy() - old['obv_c'])):.2e}")
for label, seasons in (("2019-2024", TEST), ("2017-2018", EARLY)):
    m = np.isin(season, seasons)
    g = N.gain((mine[m] - car[m]) ** 2, (row["obvious"].to_numpy()[m] - car[m]) ** 2, cluster[m], season[m])
    out(f"  row over the obvious count, carries, {label}: {N.txt(g)}; {N.seas(g[3])}")

# ---- the test (I1060)
value = np.where(np.isfinite(mine), mine, row["raw"].to_numpy())  # 2016 has no earlier fit: the raw product
every = backtest.steps(Gateway().calendar, board.base.cadence, range(2016, N.LAST + 1), board.base.run)


def moved(x, seed):
    """x moved among QBs of the same week."""
    rng, v = np.random.default_rng(seed), x.copy()
    for t in np.unique(cluster):
        ix = np.flatnonzero(cluster == t)
        v[ix] = x[rng.permutation(ix)]
    return v


def forecast(b, x=None):
    """The crude forecaster's QB rushing yards, with `x` as one more input, averaged over the seeds:
    mean, q10, q50, q90 on the board's test rows, in `rows`' order (NaN elsewhere)."""
    feats = None if x is None else board.features.join(rows.select("gsis_id", "game_id").with_columns(qb_row=pl.Series(x)), on=["gsis_id", "game_id"], how="left", maintain_order="left")
    runs = [b.forecast((), extra=[] if x is None else ["qb_row"], feats=feats, seed=sd).sort("gsis_id", "game_id") for sd in seeds_all]
    got = runs[0].select("gsis_id", "game_id").with_columns(pl.Series(n, np.mean([r[n].to_numpy() for r in runs], axis=0)) for n in ("mean", "q10", "q50", "q90"))
    j = rows.select("gsis_id", "game_id").join(got, on=["gsis_id", "game_id"], how="left", maintain_order="left")
    return {n: j[n].to_numpy().astype(float) for n in ("mean", "q10", "q50", "q90")}


def squared(a, b, m, y):
    return N.gain((a["mean"][m] - y[m]) ** 2, (b["mean"][m] - y[m]) ** 2, cluster[m], season[m])


def reading(a, b, m, label):
    qa, qb_ = (np.column_stack([f[n][m] for n in ("q10", "q50", "q90")]) for f in (a, b))
    pa, pb = M.pinball(qa, yds[m]), M.pinball(qb_, yds[m])
    g = N.gain(pa, pb, cluster[m], season[m])
    cov = [100 * float(((yds[m] >= f["q10"][m]) & (yds[m] <= f["q90"][m])).mean()) for f in (b, a)]
    out(f"  {label}: range score removed {N.txt(g)}; {N.seas(g[3])}; 80% coverage {cov[0]:.1f}% -> {cov[1]:.1f}%")


base, plus = forecast(board), forecast(board, value)
saved = pl.read_parquet(sorted((N.data_dir() / "outputs" / "crude-forecaster" / "qb_rushing_next_lasso").glob("*/history.parquet"))[0])
pub = rows.join(saved.select("gsis_id", "game_id", pub="mean"), on=["gsis_id", "game_id"], how="left", maintain_order="left")["pub"].to_numpy()
m = np.isin(season, TEST)
out(f"\n== I1060. Without the row against the saved published forecast: mean absolute difference {np.abs(base['mean'][m] - pub[m]).mean():.3f} yards (five seeds averaged here)")
g = squared(plus, base, m, yds)
out(f"  2019-2024, {int(m.sum()):,} rows: squared error removed {N.txt(g)}; {N.seas(g[3])}")
N.keep(out, "I1060 2019-2024", g)
reading(plus, base, m, "2019-2024")
copies = []
for k in range(N.COPIES):
    copies.append(squared(forecast(board, moved(value, N.SEED + k)), base, m, yds)[0])
out(f"  19 copies (carries moved among QBs of the week): best {N.pct(max(copies))}, mean {N.pct(float(np.mean(copies)))}")
passes = g[0] >= 0.005 and g[1] > 0 and g[0] > max(copies) and sum(v > 0 for v in g[3].values()) >= 4
out(f"  pass rule (+0.5% or more, interval above zero, beats 19 copies, 4 of 6 seasons): {'PASS' if passes else 'FAIL'}")

# ---- W14: 2017-2018, fit from 2016
early = replace(board, test=[s.index for s in every if s.season in EARLY], preds={})
m2 = np.isin(season, EARLY)
base2, plus2 = forecast(early), forecast(early, value)
g2 = squared(plus2, base2, m2, yds)
out(f"\n== W14, 2017-2018, {int(m2.sum()):,} rows: {N.txt(g2)}; {N.seas(g2[3])}; {'REVERSAL: blocks shipping' if g2[2] < 0 else 'no reversal'}")
N.keep(out, "I1060 2017-2018", g2)
reading(plus2, base2, m2, "2017-2018")

# ---- planted: a shuffled twin of the carries written into the yards
twin = moved(value, N.SEED + 500)
z = (twin - twin.mean()) / twin.std()
size = float(np.sqrt(0.02 * np.mean((base["mean"][m] - yds[m]) ** 2)))
for label, y in (("planted 2%", yds + size * z), ("nothing planted", yds)):
    at = board.outcomes.join(rows.select("gsis_id", "game_id").with_columns(new=pl.Series(y)), on=["gsis_id", "game_id"], how="left", maintain_order="left")
    assert at.height - at["new"].null_count() == rows.height  # every board row takes its planted value
    b = replace(board, outcomes=at.with_columns(y=pl.coalesce("new", "y")).drop("new"), preds={})
    gp = squared(forecast(b, twin), forecast(b), m, y)
    out(f"  {label}: the twin adds {N.txt(gp)}")
out(f"\n== Finished {N.now()}")
out.save()
