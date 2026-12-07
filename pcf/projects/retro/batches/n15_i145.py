# ruff: noqa: E501
"""N15 / I145: the yardstick's lasso fit on (1-w) x outcome + w x teacher (player-opportunity's R2 walk-forward rest
forecast x the position's earlier-seasons yards per opportunity), rushing and receiving rest boards, against the plain fit.
The penalty is picked and the ranges are made against the TRUE outcome. Run from pcf/ -> n15_i145.txt"""
from __future__ import annotations

import json

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
from pcf.baselines.common import fit_offsets, weighted_quantiles  # noqa: E402
from pcf.baselines.crude import fitting as FT  # noqa: E402
from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.baselines.crude.model import with_experts  # noqa: E402
from pcf.baselines.lasso import ALPHAS, fit_lasso, predict_lasso, weighted_mse  # noqa: E402
from pcf.composites.player_opportunity import build as B  # noqa: E402
from pcf.composites.player_opportunity import frame as F  # noqa: E402
from pcf.composites.player_opportunity import ros as R  # noqa: E402
from pcf.data.gateway import END_OF_TIME, Gateway  # noqa: E402
from pcf.validation import backtest  # noqa: E402

c = pl.col
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
OUT: list[str] = []
CSV: list[dict] = []


def say(s=""):
    print(s, flush=True)
    OUT.append(s)


def soft_expert(base, added):
    cls = with_experts(base, added)

    def fit(self, train):
        x = train.select(self.columns).to_numpy().astype(float)
        y, ys, w = (train[k].to_numpy().astype(float) for k in ("y", "y_soft", "weight"))
        cut = int(len(y) * (1 - FT.HOLDOUT))
        early = fit_lasso(x[:cut], ys[:cut], w[:cut], ALPHAS)
        alpha = float(ALPHAS[int(np.argmin([weighted_mse(predict_lasso(m, x[cut:]), y[cut:], w[cut:]) for m in early]))])
        (m,) = fit_lasso(x[:cut], ys[:cut], w[:cut], [alpha])
        held = predict_lasso(m, x[cut:])
        edges = weighted_quantiles(held, w[cut:], FT.BIN_LEVELS)
        resid = train[cut:].select(*self.by, "weight").with_columns(resid=pl.Series(y[cut:] - held), bin=pl.Series(np.searchsorted(edges, held), dtype=pl.Int32))
        (full,) = fit_lasso(x, ys, w, [alpha])
        return {"method": "lasso", "lasso": full, "alpha": alpha, "edges": edges, "offsets": fit_offsets(resid, [*self.by, "bin"]), "season": "y_s"}

    return type(cls.__name__ + "_soft", (cls,), {"fit": fit})()


def forecast(board, added, teacher, w, test):
    """teacher: keys + t (yards). Rows without one keep their outcome."""
    def transform(pool):
        return pool.join(teacher, on=board.keys, how="left").with_columns(y_soft=(1 - w) * c("y") + w * c("t").fill_null(c("y"))).drop("t")

    seasons = {s.index: s.season for s in board.steps}
    out = backtest.walk(soft_expert(board.base, added), board.features, board.outcomes, board.steps, test, Y.REFIT, train_transform=transform)
    return out.join(board.outcomes.select(*board.keys, "y"), on=board.keys).with_columns(season=c("step").replace_strict(seasons))


def by_season(new, base, keys):
    j = new.select(*keys, "season", "y", n="mean").join(base.select(*keys, o="mean"), on=keys)
    per = j.group_by("season").agg(a=((c("n") - c("y")) ** 2).sum(), b=((c("o") - c("y")) ** 2).sum()).sort("season")
    return {int(s): 1 - a / b for s, a, b in per.iter_rows()}


# the teacher
d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
r2 = pl.concat([R.rung(d, 2, picks, [2016], 2014, team="_sat"), R.rung(d, 2, picks, list(range(2017, 2025)), 2016, team="_sat")])
pg = Gateway().view(END_OF_TIME, "in_season", {"player_game": ("roster", "stats")}).table("player_game")
pg = pg.filter(c("season").is_between(2014, 2024))

for target, side, yards in (("rushing", "carries", "rushing_yards"), ("receiving", "targets", "receiving_yards")):
    rates = []
    for s in range(2016, 2025):
        g = pg.filter(c("season") < s).group_by("position").agg(a=c(yards).fill_null(0).sum(), b=c(side).fill_null(0).sum())
        rates.append(g.select(season=pl.lit(s), pos="position", ypo=c("a") / c("b")))
    rates = pl.concat(rates)
    board = Y.load_board(target, "rest")
    teach = (r2.select(*B.KEYS, x=c(f"{side}_pred")).join(board.features.select(*board.keys, season="step_season", pos="position", step="step"), on=board.keys, how="right")
             .join(rates, on=["season", "pos"], how="left").with_columns(t=c("x") * c("ypo")))
    teacher = teach.select(*board.keys, "t")
    seasons = {s.index: s.season for s in board.steps}
    j = teach.join(board.outcomes.select(*board.keys, "y"), on=board.keys).drop_nulls(["t", "y"])
    say(f"\n== {target} rest board: {board.features.height:,} rows, teacher on {teacher['t'].is_not_null().mean():.3f}; teacher mean {j['t'].mean():.2f} vs outcome {j['y'].mean():.2f} yards, r {np.corrcoef(j['t'], j['y'])[0, 1]:.3f}")
    for window, years in (("2019-2024", range(2019, 2025)), ("2017-2018 (earlier)", range(2017, 2019))):
        test = [i for i, s in seasons.items() if s in years]
        for added in (("participation",), ()):
            name = "beside participation" if added else "crude inputs only"
            plain = forecast(board, added, teacher, 0.0, test)
            if added and window == "2019-2024":
                ref = board.forecast(added).select(*board.keys, r="mean")
                gap = plain.join(ref, on=board.keys).select((c("mean") - c("r")).abs().max()).item()
                say(f"  check: w=0 against the yardstick's own forecast, largest difference {gap:.2e}")
            for w in (0.5, 0.25, 0.75):
                new = forecast(board, added, teacher, w, test)
                g = Y.gain(new, plain, board.keys)
                per = by_season(new, plain, board.keys)
                line = f"  {window:20s} {name:21s} w={w:.2f}: {pct(g.share)} ({pct(g.lo)} to {pct(g.hi)}); range score {pct(g.range_share)} ({pct(g.range_lo)} to {pct(g.range_hi)})"
                if w == 0.5 and added:
                    cps = []
                    for sd in range(1, 20):
                        sh = teach.with_columns(t=c("t").shuffle(seed=sd).over("step", "pos")).select(*board.keys, "t")
                        cps.append(Y.gain(forecast(board, added, sh, w, test), plain, board.keys).share)
                    line += f"; copies' best {pct(max(cps))}; counts {g.lo > 0 and g.share > max(cps)}"
                say(line + " [" + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items()) + "]")
                CSV += [{"board": target, "window": window, "inputs": name, "w": w, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g.share} for s, v in per.items()]
    # added after the results: the teacher rescaled to the outcome's level on earlier seasons' board rows (2016 unscaled)
    m = teach.join(board.outcomes.select(*board.keys, "y"), on=board.keys, how="left")
    scale = pl.DataFrame([{"season": s, "k": 1.0 if s == 2016 else m.filter((c("season") < s) & c("t").is_not_null() & c("y").is_not_null()).select(c("y").sum() / c("t").sum()).item()} for s in range(2016, 2025)])
    level = teach.join(scale, on="season", how="left").select(*board.keys, t=c("t") * c("k"))
    test = [i for i, s in seasons.items() if s >= 2019]
    plain = forecast(board, ("participation",), teacher, 0.0, test)
    for w in (0.5, 0.25):
        new = forecast(board, ("participation",), level, w, test)
        g = Y.gain(new, plain, board.keys)
        per = by_season(new, plain, board.keys)
        say(f"  added: teacher rescaled to the outcome's level, w={w:.2f}: {pct(g.share)} ({pct(g.lo)} to {pct(g.hi)}); range score {pct(g.range_share)} [" + " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in per.items()) + "]")
        CSV += [{"board": target, "window": "2019-2024", "inputs": "beside participation, rescaled teacher", "w": w, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g.share} for s, v in per.items()]
pl.DataFrame(CSV).write_csv("projects/retro/batches/n15_i145_seasons.csv")
open("projects/retro/batches/n15_i145.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")
