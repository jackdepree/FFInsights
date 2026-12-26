"""H275: is the net's edge over the lasso larger on the experts' table than on the raw box-score
columns? The same two methods, the same rows, both tables."""

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl

from common import CACHE, SEASONS, load, save, views
from pcf.baselines.lasso import FEATURES
from pcf.products.fantasy_projections import evaluate, inputs, ranges, walk

c = pl.col
KEYS = ["gsis_id", "game_id"]


def main() -> None:
    f = load("frame")
    g = f.join(load("box_features"), on=KEYS, how="inner", suffix="_box")
    V = views(f)
    cols = {"raw": list(FEATURES), "expert": inputs.EXPERT}
    with ProcessPoolExecutor(max_workers=3) as pool:
        d = {}
        for table, names in cols.items():
            for kind in ("lasso", "net"):
                pred = walk.walk(g, names, kind, pool=pool)
                save(pred, f"mean_h275_{table}_{kind}")
                d[table, kind] = evaluate.on_rows(
                    ranges.with_both(pred, g, SEASONS)["chosen"], V["yardstick"]
                )
    out = {f"{t} {k}": evaluate.summary(v) for (t, k), v in d.items()}
    edge = {t: evaluate.gain(d[t, "net"], d[t, "lasso"]) for t in cols}
    j = d["expert", "lasso"].select(*KEYS, "week_id", el="loss")
    for name, key in (("en", ("expert", "net")), ("rl", ("raw", "lasso")), ("rn", ("raw", "net"))):
        j = j.join(d[key].select(*KEYS, c("loss").alias(name)), on=KEYS)
    per = j.group_by("week_id").agg(
        e=(c("el") - c("en")).sum(), eb=c("el").sum(), r=(c("rl") - c("rn")).sum(),
        rb=c("rl").sum(), n=pl.len(),
    ).sort("week_id")
    rng = np.random.default_rng(0)
    m = per.select("e", "eb", "r", "rb").to_numpy()
    draws = m[rng.integers(0, len(m), (4000, len(m)))].sum(axis=1)
    diff = 100 * (draws[:, 0] / draws[:, 1] - draws[:, 2] / draws[:, 3])
    total = m.sum(axis=0)
    out["net edge"] = edge
    out["edge difference (expert - raw), points"] = {
        "value": float(100 * (total[0] / total[1] - total[2] / total[3])),
        "lo": float(np.quantile(diff, 0.05)),
        "hi": float(np.quantile(diff, 0.95)),
    }
    print(json.dumps(out, indent=1))
    (CACHE / "h275.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
