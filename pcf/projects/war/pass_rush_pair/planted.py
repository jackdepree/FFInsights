"""RULES.md "Can it see it?": outcomes planted on the real men and ratings, before any result.
`python projects/war/pass_rush_pair/planted.py > projects/war/pass_rush_pair/planted.txt`. No real outcome
is joined to a rating: the only thing taken from outcomes is how much of a game's rate is the man."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402

c = pl.col
R, REPS, B = 0.40, 200, 500  # planted correlation of the best mix with the next season
TARGETS = [0.0, 0.009, 0.02, 0.04]


def main() -> None:
    men, games = core.load()
    r = core.rated(men, games, list(range(core.FIRST, 2024)))
    p = core.pairs(men, r).select("gsis_id", "season", "grp", "mover", "zv", "zw", "bar").with_columns(y=pl.lit(0.0))
    v, w = p["zv"].to_numpy(), p["zw"].to_numpy()
    rho = float(np.corrcoef(v, w)[0, 1])
    res = w - rho * v
    res /= res.std()
    # b (the part only WAR adds) giving each true advantage over the better single
    grid = np.linspace(0, R, 20001)
    a = np.sqrt(R**2 - grid**2)
    adv = R - np.maximum(a, a * rho + grid * np.sqrt(1 - rho**2))
    mid = adv[grid <= R * np.sqrt((1 - rho) / 2)]
    levels = []
    for t in TARGETS:
        ix = 0 if t == 0 else int(np.argmin(np.abs(mid - t))) if t <= mid.max() + 5e-4 else int(np.flatnonzero((adv >= t) & (grid > R * np.sqrt(1 - rho**2)))[0])
        levels.append((t, float(a[ix]), float(grid[ix]), float(adv[ix])))
    print(f"ratings correlate {rho:.3f} over {p.height} pairs; the most a half-and-half truth can add over either: {mid.max():+.4f} at r = {R}")

    # game level: the share of a game rate's variance that is the man's season (outcomes only)
    g = games.filter((c("season") >= 2019) & (c("snaps") >= 10)).with_columns(rate=c("hs") / c("snaps"))
    g = g.join(men.filter(c("snaps") >= 150).select("gsis_id", "season", "grp"), on=["gsis_id", "season"])
    g = g.with_columns(dev=c("rate") - (c("rate") * c("snaps")).sum().over("season", "grp") / c("snaps").sum().over("season", "grp"))
    total = float((g["dev"] ** 2 * g["snaps"]).sum() / g["snaps"].sum())
    man = g.group_by("gsis_id", "season").agg(m=(c("dev") * c("snaps")).sum() / c("snaps").sum(), n=c("snaps").sum(), k=pl.len())
    between = float((man["m"] ** 2 * man["n"]).sum() / man["n"].sum())
    within = total - between
    between_true = between - within / float(man["k"].mean())
    f = between_true / total
    print(f"share of a game's hit-or-sack rate that is the man's season: {f:.3f}")

    ev = p.filter(c("season").is_in(core.DEV)).with_row_index("row")
    mg = games.filter(c("snaps") >= 10).select("gsis_id", season=c("season") - 1, snaps="snaps")
    mg = ev.select("gsis_id", "season", "row").join(mg, on=["gsis_id", "season"]).sort("row")
    rows, gsn = mg["row"].to_numpy(), mg["snaps"].to_numpy().astype(float)
    players = ev["gsis_id"].to_numpy()
    mv = ev["mover"].to_numpy()
    W = {
        "movers": core.draws(players[mv], B),
        "all men": core.draws(players, B),
        "game to game": core.draws(players[rows], B) * gsn,
    }
    point = {"movers": np.ones((1, mv.sum())), "all men": np.ones((1, len(mv))), "game to game": gsn[None, :]}
    devmask = p["season"].is_in(core.DEV).to_numpy()
    rng = np.random.default_rng(11)
    for t, al, bl, true in levels:
        found = {(s, m): 0 for s in W for m in ("pair", "half")}
        est = {(s, m): [] for s in W for m in ("pair", "half")}
        for _ in range(REPS):
            y = al * v + bl * res + np.sqrt(1 - R**2) * rng.standard_normal(len(v))
            out, _w = core.predictions(p, core.DEV, y)
            assert out.height == devmask.sum()
            yd = y[devmask]
            yg = np.sqrt(f / 1) * yd[rows] + np.sqrt(1 - f) * rng.standard_normal(len(rows))
            x = {"pair": out["pair"].to_numpy(), "half": out["half"].to_numpy() if "half" in out.columns else (out["zv"].to_numpy() + out["zw"].to_numpy()) / 2}
            for s in W:
                sel = (lambda a_: a_[mv]) if s == "movers" else (lambda a_: a_) if s == "all men" else (lambda a_: a_[rows])
                yy = yg if s == "game to game" else sel(yd)
                for WW, keep in ((point[s], False), (W[s], True)):
                    base = np.maximum(core.corr(WW, sel(out["zv"].to_numpy()), yy), core.corr(WW, sel(out["zw"].to_numpy()), yy))
                    for m in ("pair", "half"):
                        d = core.corr(WW, sel(x[m]), yy) - base
                        if keep:
                            found[s, m] += np.quantile(d, 0.05) > 0
                        else:
                            est[s, m].append(float(d[0]))
        print(f"\ntrue advantage {true:+.4f} (VOE part {al:.3f}, WAR's own part {bl:.3f})")
        for s in W:
            for m in ("pair", "half"):
                q = np.quantile(est[s, m], [0.1, 0.5, 0.9])
                print(f"  {s:13s} {m}: found {found[s, m] / REPS:.0%}; measured {q[1]:+.4f} (80% of runs {q[0]:+.4f} to {q[2]:+.4f})")



def on_the_bar() -> None:
    """I1800: the pair's ratings carry something the bar lacks, of a known size."""
    men, games = core.load()
    r = core.rated(men, games, list(range(core.FIRST, 2024)))
    p = core.pairs(men, r).select("gsis_id", "season", "grp", "mover", "zv", "zw", "bar").with_columns(y=pl.lit(0.0))
    bar, half = p["bar"].to_numpy(), ((p["zv"] + p["zw"]) / 2).to_numpy()
    res = half - bar * (half @ bar) / (bar @ bar)
    res /= res.std()
    ev = p.filter(c("season").is_in(core.DEV))
    mv, players = ev["mover"].to_numpy(), ev["gsis_id"].to_numpy()
    W = {"movers": core.draws(players[mv], B), "all men": core.draws(players, B)}
    devmask = p["season"].is_in(core.DEV).to_numpy()
    rng = np.random.default_rng(12)
    for true in (0.0, 0.015, 0.03, 0.06):
        al = R - true
        bl = np.sqrt(R**2 - al**2)
        found, est = {s: 0 for s in W}, {s: [] for s in W}
        for _ in range(REPS):
            y = al * bar + bl * res + np.sqrt(1 - R**2) * rng.standard_normal(len(bar))
            out, _w = core.predictions(p, core.DEV, y)
            yd = y[devmask]
            for s in W:
                sel = (lambda a_: a_[mv]) if s == "movers" else (lambda a_: a_)
                t, b0 = sel(out["top"].to_numpy()), sel(out["bar"].to_numpy())
                d = core.corr(W[s], t, sel(yd)) - core.corr(W[s], b0, sel(yd))
                found[s] += np.quantile(d, 0.05) > 0
                est[s].append(float(np.corrcoef(t, sel(yd))[0, 1] - np.corrcoef(b0, sel(yd))[0, 1]))
        print(f"\non the bar, true gain {true:+.3f}")
        for s in W:
            q = np.quantile(est[s], [0.1, 0.5, 0.9])
            print(f"  {s:13s} found {found[s] / REPS:.0%}; measured {q[1]:+.4f} (80% of runs {q[0]:+.4f} to {q[2]:+.4f})")


if __name__ == "__main__":
    main()
    on_the_bar()
