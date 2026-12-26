"""The planted checks that came out empty at 1 point: how large an effect each QB test can see."""

from concurrent.futures import ProcessPoolExecutor

import importlib

import polars as pl

from common import SEASONS, load, views
from pcf.products.fantasy_projections import evaluate, ranges, walk

c = pl.col
tests = importlib.import_module("07_tests")


def main() -> None:
    f = load("frame")
    V = views(f)
    with ProcessPoolExecutor(max_workers=3) as pool:
        for name, kind in (("qb_absent", "lasso"), ("qb_absent", "net"), ("run_game", "net"),
                           ("pressure", "net")):
            base_cols, add, view, _, plant = tests.TESTS[name]
            g = f.filter(c("position") == "QB")
            for size in (2.0, 3.0):
                p = evaluate.planted(g, plant, size)
                d = [
                    evaluate.on_rows(
                        ranges.with_both(walk.walk(p, cols, kind, pool=pool), p, SEASONS)["chosen"],
                        V[view],
                    )
                    for cols in ([*base_cols, *add], base_cols)
                ]
                print(f"{name} {kind} planted {size} pt/sd: {evaluate.fmt(evaluate.gain(*d))}", flush=True)


if __name__ == "__main__":
    main()
