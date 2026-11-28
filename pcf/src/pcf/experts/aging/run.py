"""Aging's build, step by step (decision 0056). Reports go to `projects/aging/build/`, cached walks
to `interim/aging_build/`. The 2025 vault stays closed: no 2025 outcome is read.

    python -m pcf.experts.aging.run data        # the player-game and player-season tables
    python -m pcf.experts.aging.run next        # rungs 1-7: the ladder, trees, nulls, ranges
    python -m pcf.experts.aging.run career      # rungs 8-10: seasons and snaps left
    python -m pcf.experts.aging.run ideas       # I157, I158, I188
    python -m pcf.experts.aging.run yardstick   # next season's share on the rest-of-season boards
    python -m pcf.experts.aging.run checks      # the leakage checks
    python -m pcf.experts.aging.run recal       # I200: the still-playing chance recalibrated (after next)
    python -m pcf.experts.aging.run history     # the saved outputs and the MLflow attempt
"""

from __future__ import annotations

import argparse

import numpy as np


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="aging.run")
    p.add_argument("command", choices=["data", "next", "career", "ideas", "yardstick", "checks",
                                       "recal", "history"])  # fmt: skip
    p.add_argument("--no-log", action="store_true")
    p.add_argument("--refresh", action="store_true")
    a = p.parse_args(argv)
    if a.command == "data":
        from pcf.experts.aging import data as D

        D.games(a.refresh)
        print(D.seasons(a.refresh).height, "player-seasons")
    elif a.command == "next":
        from pcf.experts.aging import report as R

        R.next_season()
    elif a.command == "career":
        from pcf.experts.aging import career as C

        C.report()
    elif a.command == "ideas":
        from pcf.experts.aging import ideas as I

        I.report()
    elif a.command == "yardstick":
        from pcf.experts.aging import downstream as Y

        Y.report()
    elif a.command == "checks":
        from pcf.experts.aging import checks as Ch

        Ch.report()
    elif a.command == "recal":
        from pcf.experts.aging import recal as Rc

        Rc.report()
    elif a.command == "history":
        from pcf.experts.aging import history as H

        H.save(no_log=a.no_log)


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
