"""Checks on the net and the blend on it:

- `rebuild`: the net walk and the blend made again from scratch equal the saved history;
- `seeds`: the blend's gain with four other sets of five seeds, in each format;
- `leak`: with the weeks after a cutoff deleted and the outcomes from the cutoff on shuffled, the
  net's, the bar's and the blend's forecasts and ranges up to the cutoff don't change;
- `null`: 19 copies with the net's forecasts shuffled within position and week add nothing.

    uv run python projects/fantasy-projections/build/16_netchecks.py rebuild seeds leak null
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl

from common import CACHE, SEASONS, load, views
from pcf.config import get_config
from pcf.products.fantasy_projections import bar, blend, evaluate, inputs, line, ranges, walk

c = pl.col
KEYS = ["gsis_id", "game_id"]
TARGET = {"half": "y", "ppr": "y_ppr", "standard": "y_standard"}
OFFSETS = (0, 100, 200, 300, 400)
CUTOFFS = (202210, 202410)


def seeded_job(job):
    """`walk.walk_position` with every seed moved by `offset` (0: as shipped)."""
    offset, rest = job
    one = getattr(walk, "_as_shipped", walk._one_net)
    walk._as_shipped = one
    walk._one_net = lambda xs, ys, w, units, seed, epochs, val=None: one(
        xs, ys, w, units, seed + offset, epochs, val
    )
    return walk.walk_position(rest)


def net_walk(g: pl.DataFrame, pool, offset: int = 0) -> pl.DataFrame:
    need = list(dict.fromkeys([*KEYS, "position", "season", "week_id", "y", *inputs.EXPERT]))
    jobs = [
        (
            offset,
            (
                g.filter(c("position") == p).select(need),
                list(inputs.EXPERT),
                "net",
                "y",
                walk.FIRST_PRED,
            ),
        )
        for p in walk.POSITIONS
    ]
    return pl.concat(list(pool.map(seeded_job, jobs)))


def in_format(f: pl.DataFrame, fmt: str) -> pl.DataFrame:
    return f.with_columns(y=c(TARGET[fmt]), r1=line.points(f, fmt, "m_"))


def the_bar(f: pl.DataFrame, fmt: str) -> pl.DataFrame:
    """The bar's raw walk-forward means, as 12_outputs blends them (the scored files start later)."""
    if fmt == "half":
        return load("bar_ridge").select(*KEYS, "mean")
    fit = json.loads((CACHE / "outputs.json").read_text(encoding="utf-8"))[f"{fmt} bar fit"]
    return bar.walk_fit(in_format(f, fmt), fit).select(*KEYS, "mean")


def blended(b, ours, g) -> pl.DataFrame:
    mix, _ = blend.blend(b, ours, g, SEASONS)
    return ranges.with_both(mix, g, SEASONS)["chosen"]


def largest(a: pl.DataFrame, b: pl.DataFrame, cols=("mean",)) -> tuple[int, float]:
    """(rows compared, largest absolute difference) on shared keys."""
    x = a.select(*KEYS, *cols).drop_nulls().join(b.select(*KEYS, *cols), on=KEYS, suffix="_b")
    worst = max(float((x[n] - x[f"{n}_b"]).abs().max()) for n in cols)
    return x.height, worst


def rebuild(f, pool) -> dict:
    out = {}
    (run,) = sorted(
        (get_config().zone("outputs") / "fantasy-projections" / "ecr_blend").iterdir(),
        key=lambda p: p.stat().st_mtime,
    )[-1:]
    saved = pl.read_parquet(run / "history.parquet")
    for fmt in TARGET:
        g = in_format(f, fmt)
        ours = net_walk(g, pool)
        mine = load("mean_expert_net") if fmt == "half" else load(f"scored_net_{fmt}")
        rows, worst = largest(ours, mine)
        d = blended(the_bar(f, fmt), ours, g)
        h = saved.filter(c("quantity") == f"fantasy_points_{fmt}")
        n, gap = largest(h, d, ("mean", "q10", "q50", "q90"))
        out[fmt] = {
            "run": run.name,
            "net rows": rows,
            "net largest difference": worst,
            "history rows": h.height,
            "compared": n,
            "blend largest difference": gap,
        }
        print(fmt, out[fmt], flush=True)
    return out


def seeds(f, pool) -> dict:
    V = views(f)
    out = {}
    for fmt in TARGET:
        g = in_format(f, fmt)
        e = evaluate.on_rows(load(f"scored_bar_{fmt}"), V["yardstick"])
        lasso = evaluate.on_rows(
            pl.read_parquet(
                CACHE.parent / "fp_build_lassoblend" / f"scored_ecr_blend_{fmt}.parquet"
            ),
            V["yardstick"],
        )
        b = the_bar(f, fmt)
        res = []
        for offset in OFFSETS:
            a = evaluate.on_rows(
                blended(b, net_walk(g, pool, offset), g), V["yardstick"]
            )
            res.append(
                {
                    "offset": offset,
                    "vs bar": evaluate.gain(a, e),
                    "vs lasso blend": evaluate.gain(a, lasso),
                    "by season": evaluate.by(a, e, "season"),
                }
            )
            print(
                fmt,
                offset,
                evaluate.fmt(res[-1]["vs bar"]),
                "| vs lasso blend",
                evaluate.fmt(res[-1]["vs lasso blend"]),
                res[-1]["by season"],
                flush=True,
            )
        out[fmt] = res
    return out


def leak(f, pool) -> dict:
    out = {}
    full = {"net": load("mean_expert_net"), "bar": the_bar(f, "half")}
    full["blend"] = blended(full["bar"], full["net"], f)
    rng = np.random.default_rng(7)
    for cut in CUTOFFS:
        g = f.filter(c("week_id") <= cut)
        later = (g["week_id"] >= cut).to_numpy()
        for col in ["y", *[n for n in g.columns if n.startswith("a_") and g[n].dtype.is_numeric()]]:
            v = g[col].to_numpy().copy()
            v[later] = rng.permutation(v[later])
            g = g.with_columns(pl.Series(col, v, dtype=g[col].dtype, strict=False).fill_nan(None))
        new = {"net": net_walk(g, pool), "bar": bar.walk_fit(g, "ridge").select(*KEYS, "mean")}
        new["blend"] = blended(new["bar"], new["net"], g)
        early = g.select(KEYS)
        res = {}
        for k in new:
            cols = ("mean", "q10", "q50", "q90") if k == "blend" else ("mean",)
            res[k] = largest(new[k].join(early, on=KEYS), full[k], cols)
        out[str(cut)] = res
        print("leak", cut, res, flush=True)
    return out


def null(f, pool) -> dict:
    V = views(f)
    e = evaluate.on_rows(load("scored_bar_half"), V["yardstick"])
    info = f.select(*KEYS, "position", "week_id")
    ours = load("mean_expert_net").join(info, on=KEYS).sort("position", "week_id", *KEYS)
    gains = []
    for seed in range(19):
        fake = ours.with_columns(
            mean=c("mean").shuffle(seed=seed).over("position", "week_id")
        ).select(*KEYS, "mean")
        a = evaluate.on_rows(blended(the_bar(f, "half"), fake, f), V["yardstick"])
        gains.append(evaluate.gain(a, e))
        print("null", seed, evaluate.fmt(gains[-1]), flush=True)
    real = evaluate.gain(evaluate.on_rows(load("scored_ecr_blend_half"), V["yardstick"]), e)
    return {
        "copies": gains,
        "real": real,
        "copies below real": sum(g["gain"] < real["gain"] for g in gains),
    }


def main(names: list[str]) -> None:
    f = load("frame")
    todo = {"rebuild": rebuild, "seeds": seeds, "leak": leak, "null": null}
    with ProcessPoolExecutor(max_workers=3) as pool:
        for name in names:
            out = todo[name](f, pool)
            (CACHE / f"net_{name}.json").write_text(json.dumps(out, default=str), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
