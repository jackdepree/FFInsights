# ruff: noqa: E501, I001
"""N28: I961 with I1060, the QB rushing row's carries as one more input of the published QB rushing
yards forecast, scored beside today's (the same board and lasso without it, and the saved history).
The average QB comes from every quarterback, as the wired form would. Bets: N28_bets.md.

Run from pcf/:  PYTHONPATH=src python projects/retro/batches/n28_row.py
"""
from __future__ import annotations

import sys
import warnings
from dataclasses import replace
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n28_common as N28  # noqa: E402
import n4_common as K4  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.composites.player_opportunity import model as M  # noqa: E402
from pcf.composites.player_opportunity import qb  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import Gateway, TableSource  # noqa: E402
from pcf.validation import backtest  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
SEEDS, COPIES = (1, 2, 3, 4, 5), 19
TEST, EARLY, WALK = list(range(2019, 2025)), [2017, 2018], list(range(2017, 2025))


def main() -> None:
    R = N28.Rep("n28_row")
    board = Y.load_board("qb_rushing", "next")
    rows = board.features.select("gsis_id", "game_id", "season", "week", "part_play").join(
        board.outcomes.select("gsis_id", "game_id", yards="y"), on=["gsis_id", "game_id"], how="left", maintain_order="left")
    src = TableSource(seasons=list(range(2010, 2025)))
    sched = src.part("team_game", "schedule").select("game_id", "season", c("week").cast(pl.Int32), "game_type").unique("game_id")
    qbs = src.part("player_game", "roster").filter(c("position") == "QB").select("gsis_id", "game_id").unique()
    st = src.part("player_game", "stats").drop("season", "week", strict=False)
    st = st.join(qbs, on=["gsis_id", "game_id"], how="semi").join(sched.filter(c("game_type") == "REG"), on="game_id")
    games = qb.qb_games(st)
    row = qb.rushing_row(rows.select("gsis_id", "game_id", c("season").cast(pl.Int32), "week", "part_play"), games, WALK)
    lined = row["carries"].to_numpy()
    lined = np.where(np.isfinite(lined), lined, row["raw"].to_numpy())
    # as wired (baselines/crude): no line, k = 8, this season so far and the one before only
    at = rows.with_columns(c("season").cast(pl.Int32)).with_row_index("i")
    value = np.full(rows.height, np.nan)
    for (s,), d in at.group_by(["season"]):
        got = qb.moment_row(d, games.filter(c("season").is_between(s - 1, s)))
        value[d["i"].to_numpy()] = got["carries"].to_numpy()
    season, week, yds = (rows[n].to_numpy().astype(float) for n in ("season", "week", "yards"))
    cluster = season * 100 + week
    R(f"I961/I1060. board rows {rows.height:,}; QB games read {games.height:,} ({games['gsis_id'].n_unique()} quarterbacks, every one with a QB roster row)")

    def moved(x, seed):
        rng, v = np.random.default_rng(seed), x.copy()
        for t in np.unique(cluster):
            ix = np.flatnonzero(cluster == t)
            v[ix] = x[rng.permutation(ix)]
        return v

    def forecast(b, x=None):
        feats = None if x is None else board.features.join(rows.select("gsis_id", "game_id").with_columns(qb_row=pl.Series(x)), on=["gsis_id", "game_id"], how="left", maintain_order="left")
        runs = [b.forecast((), extra=[] if x is None else ["qb_row"], feats=feats, seed=sd).sort("gsis_id", "game_id") for sd in SEEDS]
        got = runs[0].select("gsis_id", "game_id").with_columns(pl.Series(n, np.mean([r[n].to_numpy() for r in runs], axis=0)) for n in ("mean", "q10", "q50", "q90"))
        j = rows.select("gsis_id", "game_id").join(got, on=["gsis_id", "game_id"], how="left", maintain_order="left")
        return {n: j[n].to_numpy().astype(float) for n in ("mean", "q10", "q50", "q90")}

    def squared(a, b, m, y):
        g, lo, hi = K4.gain((a["mean"][m] - y[m]) ** 2, (b["mean"][m] - y[m]) ** 2, cluster[m])
        per = M.by_season((a['mean'][m] - y[m]) ** 2, (b['mean'][m] - y[m]) ** 2, season[m].astype(int))
        return g, lo, hi, per

    def line(label, g, window):
        R(f"  {label}: {100 * g[0]:+.2f}% (90% {100 * g[1]:+.2f} to {100 * g[2]:+.2f}); seasons " + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in sorted(g[3].items())) + f"; negative {sum(v < 0 for v in g[3].values())} of {len(g[3])}")
        for s, v in g[3].items():
            N28.ROWS.append({"idea": "I1060", "what": label, "window": window, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2]})

    def reading(a, b, m, label):
        qa, qb_ = (np.column_stack([f[n][m] for n in ("q10", "q50", "q90")]) for f in (a, b))
        g, lo, hi = K4.gain(M.pinball(qa, yds[m]), M.pinball(qb_, yds[m]), cluster[m])
        cov = [100 * float(((yds[m] >= f["q10"][m]) & (yds[m] <= f["q90"][m])).mean()) for f in (b, a)]
        R(f"  {label}: range score removed {100 * g:+.2f}% (90% {100 * lo:+.2f} to {100 * hi:+.2f}); 80% range coverage {cov[0]:.1f}% -> {cov[1]:.1f}%")

    base, plus = forecast(board), forecast(board, value)
    saved = pl.read_parquet(sorted((get_config().zone("outputs") / "crude-forecaster" / "qb_rushing_next_lasso").glob("*/history.parquet"))[0])
    pub = rows.join(saved.select("gsis_id", "game_id", pub="mean"), on=["gsis_id", "game_id"], how="left", maintain_order="left")["pub"].to_numpy()
    m = np.isin(season, TEST)
    R(f"  this run without the row against the saved published forecast: mean absolute difference {np.nanmean(np.abs(base['mean'][m] - pub[m])):.3f} yards (five seeds averaged here)")
    g = squared(plus, base, m, yds)
    gl = squared(plus, forecast(board, lined), m, yds)
    R(f"  as wired beside N27's lined row, 2019-2024: {100 * gl[0]:+.2f}% (90% {100 * gl[1]:+.2f} to {100 * gl[2]:+.2f})")
    line(f"2019-2024, {int(m.sum()):,} rows, squared error removed", g, "2019-2024")
    reading(plus, base, m, "2019-2024")
    copies = [squared(forecast(board, moved(value, 2900 + k)), base, m, yds)[0] for k in range(COPIES)]
    R(f"  19 shuffled copies (carries moved among QBs of the week): best {100 * max(copies):+.2f}%, mean {100 * np.mean(copies):+.2f}%: {'beats all' if g[0] > max(copies) else 'does NOT beat all'}")

    every = backtest.steps(Gateway().calendar, board.base.cadence, range(2016, 2025), board.base.run)
    early = replace(board, test=[s.index for s in every if s.season in EARLY], preds={})
    m2 = np.isin(season, EARLY)
    base2, plus2 = forecast(early), forecast(early, value)
    line(f"earlier 2017-2018, {int(m2.sum()):,} rows", squared(plus2, base2, m2, yds), "earlier")
    reading(plus2, base2, m2, "2017-2018")

    twin = moved(value, 2900 + 500)
    z = (twin - twin.mean()) / twin.std()
    size = float(np.sqrt(0.02 * np.mean((base["mean"][m] - yds[m]) ** 2)))
    for label, y in (("planted 2%", yds + size * z), ("nothing planted", yds)):
        at = board.outcomes.join(rows.select("gsis_id", "game_id").with_columns(new=pl.Series(y)), on=["gsis_id", "game_id"], how="left", maintain_order="left")
        assert at.height - at["new"].null_count() == rows.height
        b = replace(board, outcomes=at.with_columns(y=pl.coalesce("new", "y")).drop("new"), preds={})
        gp = squared(forecast(b, twin), forecast(b), m, y)
        R(f"  {label}: the twin adds {100 * gp[0]:+.2f}% (90% {100 * gp[1]:+.2f} to {100 * gp[2]:+.2f})")
    R.save()
    N28.save_rows("n28_row")


if __name__ == "__main__":
    main()
