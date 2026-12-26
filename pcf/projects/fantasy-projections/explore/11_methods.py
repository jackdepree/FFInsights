"""I1005 (a shallow boosted tree) and H274 (a very simple neural net) on R3's columns, walked the
same way as the lasso: a fit per position and week on all earlier weeks (half-life 4 seasons);
hyperparameters chosen once a season on the training window's latest 20%, then refit on all of it.

    uv run python projects/fantasy-projections/explore/11_methods.py
"""

from __future__ import annotations

import importlib
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl

from common import HALF_LIFE, KEYS, POSITIONS, compare, fmt, load, save, season_gains
from engine import FIRST_PRED, matrix, on_rows, ranges, walk
from round2 import bar_rows

warnings.filterwarnings("ignore")
c = pl.col
COLS = importlib.import_module("03_ladder").EXPERT_COLS
SEEDS = 5


def fit_tree(x, y, w, cut, choose):
    """choose: None picks the rounds on rows after `cut`; else the number of rounds."""
    import xgboost as xgb

    par = dict(max_depth=3, eta=0.03, min_child_weight=20, reg_lambda=1.0, nthread=1,
               objective="reg:squarederror", base_score=float(np.average(y, weights=w)))
    if choose is None:
        b = xgb.train(par, xgb.DMatrix(x[:cut], y[:cut], weight=w[:cut]), 1500,
                      evals=[(xgb.DMatrix(x[cut:], y[cut:], weight=w[cut:]), "v")],
                      early_stopping_rounds=50, verbose_eval=False)
        choose = b.best_iteration + 1
    b = xgb.train(par, xgb.DMatrix(x, y, weight=w), choose)
    return (lambda z: b.predict(xgb.DMatrix(z))), choose


def _net(xs, ys, w, units, seed, epochs, val=None):
    """One hidden layer (tanh), Adam on the full batch with weight decay. With `val`, stop when its
    loss hasn't improved for 50 epochs; returns the model, the best loss and epoch."""
    import torch

    torch.manual_seed(seed)
    m = torch.nn.Sequential(torch.nn.Linear(xs.shape[1], units), torch.nn.Tanh(),
                            torch.nn.Linear(units, 1))
    opt = torch.optim.AdamW(m.parameters(), lr=0.01, weight_decay=0.05)
    w = w / w.sum()
    best = (np.inf, 0)
    for e in range(1, epochs + 1):
        opt.zero_grad()
        (w * (m(xs)[:, 0] - ys) ** 2).sum().backward()
        opt.step()
        if val is not None:
            with torch.no_grad():
                v = float((val[2] * (m(val[0])[:, 0] - val[1]) ** 2).sum() / val[2].sum())
            if v < best[0] - 1e-5:
                best = (v, e)
            elif e - best[1] >= 50:
                break
    return m, best[0], best[1]


def fit_net(x, y, w, cut, choose, seeds=SEEDS):
    import torch

    torch.set_num_threads(1)
    mu, sd = np.average(x, 0, w), np.sqrt(np.average((x - np.average(x, 0, w)) ** 2, 0, w))
    sd[sd == 0] = 1.0
    my = np.average(y, weights=w)
    sy = np.sqrt(np.average((y - my) ** 2, weights=w))
    t = lambda a: torch.tensor(a, dtype=torch.float32)  # noqa: E731
    xs, ys, ws = t((x - mu) / sd), t((y - my) / sy), t(w)
    if choose is None:  # units and epochs, by the latest 20%
        trials = []
        for units in (8, 16):
            _, loss, ep = _net(xs[:cut], ys[:cut], ws[:cut], units, 0, 1500,
                               (xs[cut:], ys[cut:], ws[cut:]))
            trials.append((loss, units, max(ep, 20)))
        choose = min(trials)[1:]
    nets = [_net(xs, ys, ws, choose[0], s, choose[1])[0] for s in range(seeds)]

    def predict(z):
        zs = t((z - mu) / sd)
        with torch.no_grad():
            return np.stack([m(zs)[:, 0].numpy() for m in nets]) * sy + my  # seeds x rows

    return predict, choose


def walk_pos(job):
    """Out-of-sample predictions for one position: one column per seed for the net."""
    f, pos, kind = job
    g = f.filter(c("position") == pos).sort("week_id", *KEYS)
    x = matrix(g, COLS)
    y = g["y"].to_numpy().astype(float)
    week, season = g["week_id"].to_numpy(), g["season"].to_numpy()
    usable = ~np.isnan(y)
    n = SEEDS if kind == "net" else 1
    pred = np.full((n, g.height), np.nan)
    choose, choose_season, chosen = None, None, []
    for step in np.unique(week[week >= FIRST_PRED]):
        tr, te = usable & (week < step), week == step
        if tr.sum() < 100:
            continue
        s = step // 100
        w = 0.5 ** ((s - season[tr]) / HALF_LIFE)
        xt, yt = x[tr], y[tr]
        if choose_season != s:
            choose, choose_season = None, s
        cut = int(len(yt) * 0.8)
        fit = fit_net if kind == "net" else fit_tree
        model, new = fit(xt, yt, w, cut, choose)
        if choose is None:
            chosen.append((int(s), new))
        choose = new
        pred[:, te] = model(x[te])
    out = g.select(*KEYS).with_columns(*[pl.Series(f"p{i}", pred[i]) for i in range(n)])
    return pos, chosen, out.filter(c("p0").is_not_nan())


def model_walk(f: pl.DataFrame, kind: str, pool) -> tuple[pl.DataFrame, pl.DataFrame]:
    """(keys, mean) averaged over seeds, and the per-seed columns."""
    out = []
    for pos, chosen, p in pool.map(walk_pos, [(f, p, kind) for p in POSITIONS]):
        print(f"   {kind} {pos} chosen by season: {chosen}", flush=True)
        out.append(p)
    p = pl.concat(out)
    return p.select(*KEYS, mean=pl.mean_horizontal([x for x in p.columns if x.startswith("p")])), p


def scored(mean: pl.DataFrame, f: pl.DataFrame) -> pl.DataFrame:
    return on_rows(ranges(mean, f), f)


def report(name: str, d: pl.DataFrame, others: dict[str, pl.DataFrame]) -> None:
    print(f"\n{name}: score {d['loss'].mean():.4f} cover {d['cover'].mean():.3f} mse "
          f"{((d['y'] - d['mean']) ** 2).mean():.2f}")
    for n, b in others.items():
        pos = {p: round(compare(d.filter(c("position") == p), b)["gain"], 2) for p in POSITIONS}
        by = {k: float(v) for k, v in season_gains(d, b).items()}
        print(f"  vs {n}: {fmt(compare(d, b))}  by season {by}  by position {pos}", flush=True)
        for p in POSITIONS:
            print(f"      {p} {fmt(compare(d.filter(c('position') == p), b))}")


def main():
    f = load("model_frame")
    rung = load("rungs")
    bar = bar_rows()
    lasso = rung.filter(c("rung") == "R3_half")
    r1 = rung.filter(c("rung") == "R1_half")
    with ProcessPoolExecutor(max_workers=4) as pool:
        means = {}
        for kind in ("tree", "net"):
            means[kind], seeds = model_walk(f, kind, pool)
            save(means[kind], f"mean_{kind}")
            d = scored(means[kind], f)
            save(d.select(*KEYS, "week_id", "season", "position", "y", "mean", "q10", "q50", "q90",
                          "loss", "cover"), f"scored_{kind}")
            report(kind, d, {"R3 lasso": lasso, "ECR bar": bar, "R1": r1})
            if kind == "net":
                single = [scored(seeds.select(*KEYS, mean=c(f"p{i}")), f)["loss"].mean()
                          for i in range(SEEDS)]
                print("  one seed each:", [round(s, 4) for s in single])
        tree = scored(means["tree"], f)
        net = scored(means["net"], f)
        print("\nnet against tree:", fmt(compare(net, tree)))

        # planted: a pure interaction (same side of both medians: +2, else -2) in the outcome
        over = lambda x: (c(x) > c(x).median().over("position")).fill_null(False)  # noqa: E731
        g = f.with_columns(y=c("y") + pl.when(over("elo_pts") == over("part_share")).then(2.0)
                           .otherwise(-2.0))
        base = scored(walk(g, COLS), g)
        print("\nplanted interaction of +/-2 points (the lasso can't see it):")
        for kind in ("tree", "net"):
            d = scored(model_walk(g, kind, pool)[0], g)
            print(f"  {kind} vs lasso: {fmt(compare(d, base))}")


if __name__ == "__main__":
    main()
