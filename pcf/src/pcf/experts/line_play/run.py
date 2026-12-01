"""line-play's build, step by step (decision 0064). Reports go to `projects/line-play/build/`, cached
tables to `interim/line_play_build/`. The 2025 vault stays closed: no 2025 row is read.

    python -m pcf.experts.line_play.run data        # the cache, the frame, the ridge, the features
    python -m pcf.experts.line_play.run standin     # the live stand-ins against participation's poe
    python -m pcf.experts.line_play.run pass        # pass protection's ladder, copies, I300, I301
    python -m pcf.experts.line_play.run run         # run blocking's ladder
    python -m pcf.experts.line_play.run next        # next season, both ratings
    python -m pcf.experts.line_play.run sacks       # the line's part of the sack (B7)
    python -m pcf.experts.line_play.run earlier     # the earlier-seasons check (W14)
    python -m pcf.experts.line_play.run readings    # readings after the runs (the room, weeks 1-4, I300)
    python -m pcf.experts.line_play.run misses      # where the shipped pass rating misses
    python -m pcf.experts.line_play.run yardstick   # downstream on the yardstick
    python -m pcf.experts.line_play.run checks      # the leakage checks
    python -m pcf.experts.line_play.run history     # the saved outputs and the MLflow attempt
    python -m pcf.experts.line_play.run spotcheck   # the CEO's spot-check of F306 (2026-12-01)
    python -m pcf.experts.line_play.run qb          # the line's pass rating with the starter's part out (the CEO, 2026-12-01)
    python -m pcf.experts.line_play.run fade        # last season's ratings as fading priors (the CEO, 2026-12-01)
    python -m pcf.experts.line_play.run nextq       # the between-seasons pass rating with the QBs' parts out
"""

# ruff: noqa: E501

from __future__ import annotations

import argparse
import warnings


def main(argv: list[str] | None = None) -> None:
    warnings.filterwarnings("ignore")
    p = argparse.ArgumentParser(prog="line_play.run")
    p.add_argument(
        "command",
        choices=[
            "data",
            "standin",
            "pass",
            "run",
            "next",
            "sacks",
            "earlier",
            "readings",
            "misses",
            "yardstick",
            "checks",
            "history",
            "spotcheck",
            "qb",
            "fade",
            "nextq",
        ],
    )
    p.add_argument("--refresh", action="store_true")
    p.add_argument("--no-log", action="store_true")
    a = p.parse_args(argv)
    from pcf.experts.line_play import report as R

    if a.command == "data":
        from pcf.experts.line_play import data as D
        from pcf.experts.line_play import frame as F
        from pcf.experts.line_play import ladder as L
        from pcf.experts.line_play import ridge as RG

        D.build(a.refresh)
        F.team_games(a.refresh)
        RG.values(a.refresh)
        print(L.features(a.refresh).shape)
    elif a.command == "standin":
        R.standin()
    elif a.command == "pass":
        R.pass_protection()
    elif a.command == "run":
        R.run_blocking()
    elif a.command == "next":
        R.next_season()
    elif a.command == "sacks":
        R.sacks()
    elif a.command == "earlier":
        R.earlier()
    elif a.command == "readings":
        R.readings()
    elif a.command == "misses":
        R.misses()
    elif a.command == "yardstick":
        from pcf.experts.line_play import downstream as Y

        Y.report()
    elif a.command == "checks":
        from pcf.experts.line_play import checks as Ch

        Ch.report()
    elif a.command in ("spotcheck", "qb", "fade", "nextq"):
        from pcf.experts.line_play import ceo

        {
            "spotcheck": ceo.spotcheck,
            "qb": ceo.qb_line,
            "fade": ceo.fading,
            "nextq": ceo.next_season_q,
        }[a.command]()
    elif a.command == "history":
        from pcf.experts.line_play import history as H

        H.save(no_log=a.no_log)


if __name__ == "__main__":
    main()
