# ruff: noqa: E501
"""V8_RULES.md line 2: the whole build again with every VOE value scrambled. The weekly forecast and
every player value must come out as in the saved version 8 run. Writes nothing into the project.

    python projects/war/v8_checks.py <version 8 run id> <out folder>

Also saves the unit-games the forecast was fit on (with 2017, which the run's table leaves out) for
v8_rebuild.py.
"""

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.war import data as D
from pcf.experts.war import run as X

c = pl.col


def main(rid: str, folder: Path) -> None:
    got: dict[str, pl.DataFrame] = {}
    frames, ranges, check = D.frames, X.ranges, X.check_output

    def scrambled(*a, **k):
        f = frames(*a, **k)
        rng = np.random.default_rng(3)
        n = f.voe.height
        return replace(
            f,
            voe=f.voe.with_columns(
                points=pl.Series(rng.normal(0, 5, n)), chances=pl.Series(rng.uniform(0, 900, n))
            ),
        )

    def keep_units(df, cols):
        got["fit"] = df
        return ranges(df, cols)

    def keep_tables(df, keys):
        got["hist" if "gsis_id" in df.columns else "uni"] = df
        return check(df, keys)

    D.frames, X.ranges, X.check_output, X.FOLDER = scrambled, keep_units, keep_tables, folder
    X.main(log=False)
    saved = get_config().zone("outputs") / "war" / rid
    print("\n== line 2: every VOE value scrambled, against the saved run ==")
    for name, file, keys, skip in (
        ("uni", "units", ["game_id", "team", "side"], ()),
        ("hist", "history", ["gsis_id", "season", "side"], ("voe_points",)),
    ):
        a = pl.read_parquet(saved / f"{file}.parquet").sort(keys)
        b = got[name].sort(keys)
        assert a.height == b.height, (file, a.height, b.height)
        for k, t in a.schema.items():
            if k in (*skip, "run_id"):
                continue
            x, y = a[k], b[k]
            if t.is_float():
                gap = float((x.fill_null(0) - y.fill_null(0)).abs().max())
                same = gap == 0 and x.null_count() == y.null_count()
                print(f"  {file}.{k}: largest change {gap:.1e}{'' if same else '  CHANGED'}")
            else:
                print(f"  {file}.{k}: {'same' if x.equals(y) else 'CHANGED'}")
        for k in skip:
            print(f"  {file}.{k} (VOE's own, should move): largest change {float((a[k].fill_null(0) - b[k].fill_null(0)).abs().max()):.1e}")
    got["fit"].filter(c("season") == 2017).select("game_id", "team", "side", "season", "week", "Pg", "P820", "Pgu", "qb").write_parquet(folder / "early.parquet")


if __name__ == "__main__":
    seal()
    main(sys.argv[1], Path(sys.argv[2]))
