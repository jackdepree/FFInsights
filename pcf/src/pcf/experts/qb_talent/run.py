"""qb-talent's build, step by step (decision 0061). Reports go to `projects/qb-talent/build/`, cached
tables to `interim/qb_talent_build/`. The 2025 vault stays closed: no 2025 row is read.

    python -m pcf.experts.qb_talent.run data        # the dropbacks, runs, QB games (cache)
    python -m pcf.experts.qb_talent.run inseason    # the in-season update's three rungs
    python -m pcf.experts.qb_talent.run next        # next season's rungs 1-5 (after inseason)
    python -m pcf.experts.qb_talent.run runs        # designed runs (H136)
    python -m pcf.experts.qb_talent.run value       # value in points and the market check (I199)
    python -m pcf.experts.qb_talent.run map         # the map, I198, H129's re-read
    python -m pcf.experts.qb_talent.run style       # the style ability and I197
    python -m pcf.experts.qb_talent.run yardstick   # downstream on the yardstick
    python -m pcf.experts.qb_talent.run checks      # the leakage checks
    python -m pcf.experts.qb_talent.run history     # the saved outputs and the MLflow attempt
    python -m pcf.experts.qb_talent.run misses      # where the shipped next-game forecast misses
    python -m pcf.experts.qb_talent.run spotcheck   # the CEO's spot-check (backup starts, v1)
"""

from __future__ import annotations

import argparse
import warnings


def main(argv: list[str] | None = None) -> None:
    warnings.filterwarnings("ignore")
    p = argparse.ArgumentParser(prog="qb_talent.run")
    p.add_argument("command", choices=["data", "inseason", "next", "runs", "value", "map", "style",
                                       "yardstick", "checks", "history", "misses", "spotcheck"])  # fmt: skip
    p.add_argument("--no-log", action="store_true")
    p.add_argument("--refresh", action="store_true")
    a = p.parse_args(argv)
    if a.command == "data":
        from pcf.experts.qb_talent import data as D

        D.build(a.refresh)
        print(D.qb_games().height, "QB games")
    elif a.command == "inseason":
        from pcf.experts.qb_talent import report as R

        R.in_season()
    elif a.command == "next":
        from pcf.experts.qb_talent import report as R

        R.next_season()
    elif a.command == "runs":
        from pcf.experts.qb_talent import runs as Ru

        Ru.report()
    elif a.command == "value":
        from pcf.experts.qb_talent import value as V

        V.report()
    elif a.command == "map":
        from pcf.experts.qb_talent import mapping as M

        M.report()
    elif a.command == "style":
        from pcf.experts.qb_talent import style as S

        S.report()
    elif a.command == "yardstick":
        from pcf.experts.qb_talent import downstream as Y

        Y.report()
        Y.team_efficiency()
    elif a.command == "checks":
        from pcf.experts.qb_talent import checks as Ch

        Ch.report()
    elif a.command == "history":
        from pcf.experts.qb_talent import history as H

        H.save(no_log=a.no_log)
    elif a.command == "misses":
        from pcf.experts.qb_talent import history as H

        H.misses()
    elif a.command == "spotcheck":
        from pcf.experts.qb_talent import spotcheck as Sc

        Sc.report()


if __name__ == "__main__":
    main()
