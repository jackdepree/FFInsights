"""`player-opportunity` version 3 beside version 2 on identical rows: every saved model's range
score, its gain over the ECR bar under each version, and the paired v3-less-v2 gain (90%, weeks
resampled) by view, season and position.

Run before the blend's base moved to the net (2026-12-26): its `blend` rows are the lasso blend.

Version 2's run is the cache of the build at pin 2, moved to `data/interim/fp_build_v2`."""

import json

import polars as pl

from common import CACHE, SEASONS, load, views
from pcf.products.fantasy_projections import blend, evaluate, ranges

OLD = CACHE.parent / "fp_build_v2"
KEYS = ["gsis_id", "game_id"]
MODELS = [
    "r1",
    "expert_lasso",
    "expert_net",
    "blend",
    "r4",
    "vacated_lasso",
    "vacated_net",
    "takeover_lasso",
    "takeover_net",
    "lasso_ppr",
    "ecr_blend_ppr",
    "lasso_standard",
    "ecr_blend_standard",
]

f = load("frame")
V = views(f)
same_rows = (
    V["yardstick"]
    .sort(KEYS)
    .equals(views(pl.read_parquet(OLD / "frame.parquet"))["yardstick"].sort(KEYS))
)
bars = {
    fmt: (
        pl.read_parquet(CACHE / f"scored_bar_{fmt}.parquet"),
        pl.read_parquet(OLD / f"scored_bar_{fmt}.parquet"),
    )
    for fmt in ("half", "ppr", "standard")
}
bar = pl.read_parquet(CACHE / "bar.parquet")
old_bar = pl.read_parquet(OLD / "bar.parquet")
print(
    "same yardstick rows:",
    same_rows,
    "| same half-PPR bar:",
    bar.sort(KEYS).equals(old_bar.sort(KEYS)),
)

out = {}
for m in MODELS:
    new = pl.read_parquet(CACHE / f"scored_{m}.parquet")
    old = pl.read_parquet(OLD / f"scored_{m}.parquet")
    fmt = m.rsplit("_", 1)[1] if m.endswith(("_ppr", "_standard")) else "half"
    against = bar if fmt == "half" else bars[fmt][0]
    y = V["yardstick"]
    a, b, e = (evaluate.on_rows(d, y) for d in (new, old, against))
    res = {
        "v2 score": evaluate.summary(b)["score"],
        "v3 score": evaluate.summary(a)["score"],
        "v3 cover": evaluate.summary(a)["cover"],
    }
    for view, rows in V.items():
        x, z = evaluate.on_rows(new, rows), evaluate.on_rows(old, rows)
        if evaluate.paired(x, z).height:
            res[view] = {"v3 less v2": evaluate.gain(x, z)}
            if view not in ("with Thu-Sat games", "earlier 2019-21"):
                w = evaluate.on_rows(against, rows)
                res[view] |= {"v2 vs bar": evaluate.gain(z, w), "v3 vs bar": evaluate.gain(x, w)}
    for by in ("season", "position"):
        res[f"by {by}"] = {
            "v3 less v2": evaluate.by(a, b, by),
            "v2 vs bar": evaluate.by(b, e, by),
            "v3 vs bar": evaluate.by(a, e, by),
        }
    res["earlier by season"] = (
        evaluate.by(
            evaluate.on_rows(new, V["earlier 2019-21"]),
            evaluate.on_rows(old, V["earlier 2019-21"]),
            "season",
        )
        if "earlier 2019-21" in res
        else None
    )
    out[m] = res
    print(f"\n{m}: v2 {res['v2 score']:.4f} v3 {res['v3 score']:.4f}")
    for k, v in res.items():
        if isinstance(v, dict):
            print(
                "  ",
                k,
                {
                    n: evaluate.fmt(g) if isinstance(g, dict) and "gain" in g else g
                    for n, g in v.items()
                },
            )
# the blend on the net, reported beside the frozen one (decision 0110, call 1)
net = {}
for label, folder in (("v2", OLD), ("v3", CACHE)):
    frame = pl.read_parquet(folder / "frame.parquet")
    mix, _ = blend.blend(
        pl.read_parquet(folder / "bar_ridge.parquet").select(*KEYS, "mean"),
        pl.read_parquet(folder / "mean_expert_net.parquet"),
        frame,
        SEASONS,
    )
    d = ranges.with_both(mix, frame, SEASONS)["chosen"]
    y = V["yardstick"]
    a, b = evaluate.on_rows(d, y), evaluate.on_rows(bar, y)
    lasso = evaluate.on_rows(pl.read_parquet(folder / "scored_blend.parquet"), y)
    net[label] = evaluate.on_rows(d, y)
    print(
        f"\nblend on net {label}: score {evaluate.summary(a)['score']:.4f}",
        "vs bar",
        evaluate.fmt(evaluate.gain(a, b)),
        evaluate.by(a, b, "season"),
        evaluate.by(a, b, "position"),
        "| vs blend on lasso",
        evaluate.fmt(evaluate.gain(a, lasso)),
    )
print("blend on net, v3 less v2", evaluate.fmt(evaluate.gain(net["v3"], net["v2"])))
(CACHE / "versions.json").write_text(json.dumps(out, default=str), encoding="utf-8")
