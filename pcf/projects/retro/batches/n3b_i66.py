"""N3b, I66: a 50/50 blend of context-live's trees and linear means for yards.

Test seasons 2023-2024: the backtest's saved frames hold every rung on the same plays, so nothing
is refit for the primary. Secondary: a blend weight fit on each training window's last fifth.
Earlier seasons (W14): the situation rungs walked 2017-2022 on the back-history's play tables.

Run from pcf/: python projects/retro/batches/n3b_i66.py > projects/retro/batches/n3b_i66.txt
"""

from pcf.core.seal import seal

seal()

import numpy as np
import polars as pl
from n3b_common import HERE, boot_gain, fmt

from pcf.experts.context_live import back, models, plays, run

c = pl.col
rows_out = []


def report(name, window, f, tree, lin, season, games, y, w=None):
    ss = (y - y.mean()) ** 2
    blend = 0.5 * (tree + lin)
    se = {"trees": (y - tree) ** 2, "linear": (y - lin) ** 2, "blend": (y - blend) ** 2}
    if w is not None:
        se["fitted"] = (y - (w * tree + (1 - w) * lin)) ** 2
    shares = {k: 100 * (1 - v.sum() / ss.sum()) for k, v in se.items()}
    print(f"\n{name} [{window}] plays {len(y):,}; share of squared error removed (points): "
          + ", ".join(f"{k} {v:.3f}" for k, v in shares.items()))
    for k in [x for x in se if x not in ("trees",)]:
        g = boot_gain(se[k], se["trees"], games, scale=ss)
        print(f"  {k} minus trees: {fmt(g, ' pts')}")
    top = tree >= np.quantile(tree, 0.9)
    print(f"  top tenth by trees: actual {y[top].mean():.2f}; trees {tree[top].mean():.2f}, "
          f"linear {lin[top].mean():.2f}, blend {blend[top].mean():.2f}")
    for s in sorted(set(season.tolist())):
        m = season == s
        sm = ((y[m] - y[m].mean()) ** 2).sum()
        rows_out.append({"quantity": name, "window": window, "season": int(s),
                         "plays": int(m.sum()),
                         "blend_minus_trees_pts": 100 * (se["trees"][m].sum() - se["blend"][m].sum()) / sm,
                         "linear_minus_trees_pts": 100 * (se["trees"][m].sum() - se["linear"][m].sum()) / sm})
        print(f"    {s}: blend {rows_out[-1]['blend_minus_trees_pts']:+.3f}, "
              f"linear {rows_out[-1]['linear_minus_trees_pts']:+.3f} pts")


data = run.load(range(2022, 2025))
back_data = back.load(range(2016, 2025))
for name in ("rush_yards_exp", "dropback_yards_exp"):
    f = pl.scan_parquet(run.cache_dir() / "backtest" / f"{name}.parquet").filter(c("season") <= 2024).collect()
    outcome = back.BY_NAME[name]
    # the fitted weight: both rungs fit without the window's last fifth, weighed on that fifth
    w = np.zeros(f.height)
    for s in (2023, 2024):
        train = run.training_rows(data, outcome, s).sort("season", "week", "game_id", "play_id")
        cut = int(train.height * 0.8)
        early, late = train[:cut], train[cut:]
        p = {}
        for m in ("trees", "linear"):
            fit = models.fit(run.with_weights(early, s), outcome, plays.FIELD_SETS["live"], m)
            p[m] = fit.predict(late)["mean"].to_numpy()
        d = p["trees"] - p["linear"]
        ws = float(np.clip(((late["y"].to_numpy() - p["linear"]) * d).sum() / (d**2).sum(), 0, 1))
        w[f["season"].to_numpy() == s] = ws
        print(f"{name} {s}: fitted weight on the trees {ws:.2f}")
    report(name, "2023-2024 live rungs", f, f["4-live-trees:mean"].to_numpy(),
           f["3-live-linear:mean"].to_numpy(), f["season"].to_numpy(), f["game_id"].to_numpy(),
           f["y"].to_numpy().astype(float), w)
    # earlier seasons: situation fields, linear against trees
    o = back.outcome(name)
    parts = []
    for s in range(2017, 2023):
        train = run.training_rows(back_data, o, s)
        test = o.rows(back_data.filter(c("season") == s))
        cols = {}
        for m in ("trees", "linear"):
            fit = models.fit(run.with_weights(train, s), o, plays.SITUATION, m)
            cols[m] = fit.predict(test)["mean"]
        parts.append(test.select("game_id", "season", "y").with_columns(
            trees=cols["trees"], linear=cols["linear"]))
    e = pl.concat(parts)
    report(name, "earlier 2017-2022 situation rungs", e, e["trees"].to_numpy(),
           e["linear"].to_numpy(), e["season"].to_numpy(), e["game_id"].to_numpy(),
           e["y"].to_numpy().astype(float))

pl.DataFrame(rows_out).write_csv(HERE / "n3b_i66_seasons.csv")
