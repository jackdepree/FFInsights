"""uv run python -m pcf.products.stacking PROJECTIONS [--salaries FILE] [--lineups 3]

PROJECTIONS: csv or parquet with player, position, team, proj. FILE: DraftKings' CSV download or
the hand-filled xlsx, saved by hand. Without it, the week's stacks are ranked by projection."""

from __future__ import annotations

import argparse
import sys

import polars as pl

from pcf.products.stacking import tool


def show(lineup: pl.DataFrame) -> None:
    for r in lineup.iter_rows(named=True):
        mark = "*" if r["stacked"] else " "
        print(
            f"  {mark} {r['position']:3s} {r['player']:28s} {r['team']:4s} ${r['salary']:>6,d} "
            f"{r['proj']:5.1f}"
        )
    print(
        f"    total ${lineup['salary'].sum():,d}, {lineup['proj'].sum():.1f} points projected "
        "(defense not included)"
    )


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="python -m pcf.products.stacking")
    ap.add_argument("projections")
    ap.add_argument("--salaries")
    ap.add_argument("--lineups", type=int, default=3)
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    proj = tool.read_projections(args.projections)
    if not args.salaries:
        print("No salary file: the week's stacks by combined projection.")
        for r in tool.stack_ranking(proj).iter_rows(named=True):
            print(f"  {r['team']:4s} {r['qb']} + {r['receiver']}: {r['combined']}")
        print(tool.NOTE)
        return
    salaries = tool.read_salaries(args.salaries)
    players, missing = tool.pool(salaries, proj)
    if missing:
        print(
            f"{len(missing)} salaried players have no projection and were left out, e.g. "
            f"{', '.join(missing[:5])}."
        )
    for receivers, title in ((1, "QB + 1 receiver"), (2, "QB + 2 receivers (riskier)")):
        print(f"\n{title}  (* = stacked)")
        for lineup in tool.stacked_lineups(players, salaries, receivers, args.lineups):
            show(lineup)
            print()
    print(tool.NOTE)


if __name__ == "__main__":
    main()
