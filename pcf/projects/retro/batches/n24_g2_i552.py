# ruff: noqa: E501, I001
"""N24 g2, I552: I66's 50/50 blend for context-live's depth of target (air yards) and time to throw. Bets: N24_g2_bets.md.
Run from pcf/ with PYTHONPATH=src and PCF_DATA_DIR at the main checkout's data: python projects/retro/batches/n24_g2_i552.py
"""
from n24_g2_common import Out, boot_gain, fmt, c, pl, np, HERE

from pcf.experts.context_live import back, models, plays, run

out = Out("n24_g2_i552")
rows = []


def report(name, window, f, tree, lin, season, games, y):
    ss = (y - y.mean()) ** 2
    blend = 0.5 * (tree + lin)
    se_t, se_l, se_b = (y - tree) ** 2, (y - lin) ** 2, (y - blend) ** 2
    out(f"\n{name} [{window}] plays {len(y):,}; share of squared error removed (points): trees {100 * (1 - se_t.sum() / ss.sum()):.3f}, linear {100 * (1 - se_l.sum() / ss.sum()):.3f}, blend {100 * (1 - se_b.sum() / ss.sum()):.3f}")
    g = boot_gain(se_b, se_t, games, scale=ss)
    out(f"  blend minus trees: {fmt(g, ' pts')}")
    out(f"  linear minus trees: {fmt(boot_gain(se_l, se_t, games, scale=ss), ' pts')}")
    top = tree >= np.quantile(tree, 0.9)
    out(f"  top tenth by trees: actual {y[top].mean():.2f}; trees {tree[top].mean():.2f}, linear {lin[top].mean():.2f}, blend {blend[top].mean():.2f}")
    for s in sorted(set(season.tolist())):
        m = season == s
        sm = ((y[m] - y[m].mean()) ** 2).sum()
        v = 100 * (se_t[m].sum() - se_b[m].sum()) / sm
        rows.append({"test": f"{name} {window}", "season": int(s), "gain": float(v)})
        out(f"    {s}: blend minus trees {v:+.3f} pts")
    # W37: truth pulled halfway toward the linear mean (plant), and truth = trees' own mean + noise (no plant)
    rng = np.random.default_rng(20261218)
    noise = y - tree
    for label, yp in (("planted: truth moved halfway toward the linear rung", y + 0.5 * (lin - tree)),
                      ("nothing planted: truth = trees + shuffled noise", tree + rng.permutation(noise))):
        sst = ((yp - yp.mean()) ** 2)
        gp = boot_gain((yp - blend) ** 2, (yp - tree) ** 2, games, scale=sst)
        direct = 100 * (((yp - tree) ** 2).sum() - ((yp - blend) ** 2).sum()) / sst.sum()
        out(f"  W37 {label}: blend minus trees {fmt(gp, ' pts')} (direct sum {direct:+.3f})")
    return g


for name in ("air_yards_exp", "time_to_throw_exp"):
    f = pl.scan_parquet(run.cache_dir() / "backtest" / f"{name}.parquet").filter(c("season") <= 2024).collect()
    report(name, "live rungs, saved frames", f, f["4-live-trees:mean"].to_numpy(), f["3-live-linear:mean"].to_numpy(), f["season"].to_numpy(), f["game_id"].to_numpy(), f["y"].to_numpy().astype(float))
    # the saved frames' situation rungs too, same plays
    report(name, "situation rungs, saved frames", f, f["2-situation-trees:mean"].to_numpy(), f["1-situation-linear:mean"].to_numpy(), f["season"].to_numpy(), f["game_id"].to_numpy(), f["y"].to_numpy().astype(float))

back_data = back.load(range(2016, 2025))
for name in ("air_yards_exp", "time_to_throw_exp"):
    o = back.outcome(name)
    parts = []
    for s in range(2017, 2023):
        try:
            train = run.training_rows(back_data, o, s)
            test = o.rows(back_data.filter(c("season") == s))
            cols = {m: models.fit(run.with_weights(train, s), o, plays.SITUATION, m).predict(test)["mean"] for m in ("trees", "linear")}
        except Exception as e:  # noqa: BLE001
            out(f"{name} {s}: earlier-season refit failed: {type(e).__name__}: {str(e)[:120]}")
            continue
        parts.append(test.select("game_id", "season", "y").with_columns(trees=cols["trees"], linear=cols["linear"]))
    if parts:
        e = pl.concat(parts)
        report(name, "earlier 2017-2022 situation rungs", e, e["trees"].to_numpy(), e["linear"].to_numpy(), e["season"].to_numpy(), e["game_id"].to_numpy(), e["y"].to_numpy().astype(float))
    else:
        out(f"{name}: earlier seasons not testable")

pl.DataFrame(rows).write_csv(HERE / "n24_g2_i552_seasons.csv")
out.save()
