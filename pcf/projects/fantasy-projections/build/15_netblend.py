"""The shipped blend (on the net) against the ECR bar and against the blend on the lasso, in the
three scoring formats: seasons, positions, coverage, and 2021, the one earlier season that has an
ECR bar. Run after 08_ecr and 12_outputs. The lasso blend's scored rows are the files kept from the
build before the switch (`data/interim/fp_build_lassoblend`)."""

import json

import polars as pl

from common import CACHE, load, views
from pcf.products.fantasy_projections import bar, evaluate

c = pl.col
KEYS = ["gsis_id", "game_id"]
OLD = CACHE.parent / "fp_build_lassoblend"


def main() -> None:
    f = load("frame")
    V = views(f)
    V["2021"] = bar.yardstick(f, seasons=(2021,)).select(KEYS)
    out = {}
    for fmt in ("half", "ppr", "standard"):
        the_bar = load(f"scored_bar_{fmt}")
        net = load(f"scored_ecr_blend_{fmt}")
        lasso = pl.read_parquet(OLD / f"scored_ecr_blend_{fmt}.parquet")
        res = {}
        for view in ("yardstick", "2021", "QB", "ECR top 36", "departure"):
            a, b, e = (evaluate.on_rows(d, V[view]) for d in (net, lasso, the_bar))
            res[view] = {
                "rows": evaluate.paired(a, e).height,
                "net blend vs bar": evaluate.gain(a, e),
                "lasso blend vs bar": evaluate.gain(b, e),
                "net blend vs lasso blend": evaluate.gain(a, b),
                "score": {
                    k: evaluate.summary(d) for k, d in (("net", a), ("lasso", b), ("bar", e))
                },
            }
        a, b, e = (evaluate.on_rows(d, V["yardstick"]) for d in (net, lasso, the_bar))
        for by in ("season", "position"):
            res[f"by {by}"] = {
                "net blend vs bar": evaluate.by(a, e, by),
                "lasso blend vs bar": evaluate.by(b, e, by),
                "net blend vs lasso blend": evaluate.by(a, b, by),
            }
            res[f"intervals by {by}"] = {
                str(v): evaluate.gain(a.filter(c(by) == v), e.filter(c(by) == v))
                for v in sorted(a[by].unique())
            }
        res["cover by position"] = {
            name: {
                p: round(float(x["cover"].mean()), 3)
                for (p,), x in d.join(f.select(*KEYS, "position"), on=KEYS, suffix="_f").group_by(
                    "position"
                )
            }
            for name, d in (("net blend", a), ("lasso blend", b))
        }
        out[fmt] = res
        print(f"\n== {fmt}")
        for k, v in res.items():
            print(k, json.dumps(v, default=str))
    (CACHE / "netblend.json").write_text(json.dumps(out, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
