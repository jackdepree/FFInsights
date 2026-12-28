# ruff: noqa: E501
"""Decision 0150's setting against a saved run: the whole build with `VOE_IN_FORECAST` on or off,
every column of history, units and board compared with that run.

    python projects/war/setting_check.py on  <version 7 run id>            (writes projects/war/build)
    python projects/war/setting_check.py off <version 8 run id> <folder>   (writes the folder only)

"on" also runs war.split and war.team_part, so the board in use is finished. No run is logged.
"""

import sys
from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.war import run as X
from pcf.experts.war import split, team_part

c = pl.col


def compare(name: str, a: pl.DataFrame, b: pl.DataFrame, keys: list[str]) -> None:
    a, b = a.sort(keys), b.sort(keys)
    assert a.height == b.height, (name, a.height, b.height)
    print(f"\n{name}: {a.height:,} rows; columns only saved {set(a.columns) - set(b.columns) or '-'}, only now {set(b.columns) - set(a.columns) or '-'}")
    for k, t in a.schema.items():
        if k == "run_id" or k not in b.columns:
            continue
        x, y = a[k], b[k]
        if t.is_float():
            gap = float((x.fill_null(0) - y.fill_null(0)).abs().max() or 0)
            rows = int(((x.fill_null(0) - y.fill_null(0)).abs() > 1e-9).sum())
            same = rows == 0 and x.null_count() == y.null_count()
            print(f"  {k}: largest change {gap:.1e}" + ("" if same else f"  CHANGED on {rows} rows"))
        elif not x.equals(y):
            print(f"  {k}: CHANGED on {int((~x.eq_missing(y)).sum())} rows")
        else:
            print(f"  {k}: same")


def main(mode: str, rid: str, folder: Path | None) -> None:
    on = mode == "on"
    X.VOE_IN_FORECAST = on
    X.BASE, X.VERSION = X.setting(on)
    if not on:
        X.FOLDER = folder
    got: dict[str, pl.DataFrame] = {}
    check, finish = X.check_output, X.finish

    def keep(df, keys):
        got["history" if "gsis_id" in df.columns else "units"] = df
        return check(df, keys)

    def keep_board(out, log, fc, ratings, board, *a):
        got["board"] = board
        return finish(out, log, fc, ratings, board, *a)

    X.check_output, X.finish = keep, keep_board
    X.main(log=False)
    if on:
        split.main()
        team_part.write(X.FOLDER / X.BOARD, X.FOLDER, X.BOARD)
    saved = get_config().zone("outputs") / "war" / rid
    print(f"\n== VOE_IN_FORECAST {on} against saved run {rid} ==")
    for name, keys in (
        ("history", ["gsis_id", "season", "side"]),
        ("units", ["game_id", "team", "side"]),
        ("board", ["pid", "side"]),
    ):
        compare(name, pl.read_parquet(saved / f"{name}.parquet"), got[name], keys)


if __name__ == "__main__":
    seal()
    main(sys.argv[1], sys.argv[2], Path(sys.argv[3]) if len(sys.argv) > 3 else None)
