"""The brief's column tests: a planted effect first (W37), then each set of columns beside its
base, against shuffled copies of itself.

    uv run python projects/fantasy-projections/build/07_tests.py NAME [NAME ...]
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor

import polars as pl

from common import CACHE, SEASONS, load, views
from pcf.products.fantasy_projections import evaluate, inputs, ranges, walk

c = pl.col
PLANT = 1.0  # points per standard deviation of the tested column

# name: (base columns, added columns, view the rows are read on, QB rows only, planted column)
TESTS = {
    "vacated": (inputs.EXPERT, inputs.VAC, "yardstick", False, "vac_change_snap_share"),
    "vacated_departure": (inputs.EXPERT, inputs.VAC, "departure", False, "vac_change_snap_share"),
    "takeover": (inputs.VACATED, inputs.TAKEOVER, "departure", False, "next_man"),
    "defense": (inputs.EXPERT, inputs.DEFENSE, "yardstick", False, "d_pts_own"),
    "qb_absent": (inputs.EXPERT, inputs.QB_ABSENT, "QB", True, "vac_mate_targets"),
    "run_game": (inputs.EXPERT, inputs.RUN_GAME, "QB", True, "run_fcst"),
    "pressure": (inputs.EXPERT, inputs.PRESSURE, "QB", True, "pressure"),
}


def main(names: list[str]) -> None:
    f = load("frame")
    V = views(f)
    with ProcessPoolExecutor(max_workers=3) as pool:
        for spec in names:  # <test>:<lasso|net>:<copies>
            name, kind, copies = spec.split(":")
            base_cols, add, view, qb_only, plant = TESTS[name]
            g = f.filter(c("position") == "QB") if qb_only else f
            rows = V[view]

            def score(frame, cols):
                pred = walk.walk(frame, cols, kind, pool=pool)
                return ranges.with_both(pred, frame, SEASONS)["chosen"]

            def on(d):
                return evaluate.on_rows(d, rows)

            planted = evaluate.planted(g, plant, PLANT)
            found = evaluate.gain(
                on(score(planted, [*base_cols, *add])), on(score(planted, base_cols))
            )
            print(f"{name} {kind} planted {PLANT} pt/sd on {plant}: {evaluate.fmt(found)}", flush=True)
            base = score(g, base_cols)
            real = score(g, [*base_cols, *add])
            res = evaluate.gain(on(real), on(base))
            print(f"{name} {kind}: {evaluate.fmt(res)} rows {res['rows']}", flush=True)
            res["planted"] = found
            res["by season"] = evaluate.by(on(real), on(base), "season")
            res["by position"] = evaluate.by(on(real), on(base), "position")
            res["overall"] = evaluate.gain(
                evaluate.on_rows(real, V["yardstick"]), evaluate.on_rows(base, V["yardstick"])
            )
            res["earlier"] = evaluate.gain(
                evaluate.on_rows(real, V["earlier 2019-21"]),
                evaluate.on_rows(base, V["earlier 2019-21"]),
            )
            nulls = []
            for seed in range(1, int(copies) + 1):
                copy = score(evaluate.shuffled(g, add, seed), [*base_cols, *add])
                nulls.append(evaluate.gain(on(copy), on(base))["gain"])
            res["copies"] = len(nulls)
            res["beaten"] = sum(res["gain"] > n for n in nulls)
            res["copy_max"] = max(nulls)
            res["copy_mean"] = sum(nulls) / len(nulls)
            print(
                f"{name} {kind}: beats {res['beaten']}/{len(nulls)} copies (mean "
                f"{res['copy_mean']:+.2f}%, largest {res['copy_max']:+.2f}%) seasons "
                f"{res['by season']} positions {res['by position']} overall "
                f"{evaluate.fmt(res['overall'])} earlier {evaluate.fmt(res['earlier'])}",
                flush=True,
            )
            (CACHE / f"test_{name}_{kind}.json").write_text(
                json.dumps(res, default=str), encoding="utf-8"
            )


if __name__ == "__main__":
    main(sys.argv[1:])
