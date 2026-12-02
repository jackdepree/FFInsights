"""dline-play's build, step by step: `python -m pcf.experts.dline_play.run <step>` (decision 0065).

Steps: data, frame, standin, pass, rung4, run, sacks, earlier, next, consistency, misses,
late (I303), yardstick, checks, history; after the CEO's answers (2026-12-01): features,
adjustment, fade, spotcheck; after the merge: runfade (`--no-log` for a dry run), all
(every step in order).
"""

from __future__ import annotations

import argparse


def main(argv: list[str] | None = None) -> None:
    from pcf.experts.dline_play import ceo, checks, data, downstream, frame, history, ladder, report

    steps = {
        "data": lambda a: data.build(refresh=True),
        "frame": lambda a: (frame.team_games(refresh=True), ladder.features(refresh=True)),
        "standin": lambda a: report.standin(),
        "pass": lambda a: report.pass_rush(),
        "rung4": lambda a: report.rung4(),
        "run": lambda a: report.run_defense(),
        "sacks": lambda a: report.sacks(),
        "earlier": lambda a: report.earlier(),
        "next": lambda a: report.next_season(),
        "consistency": lambda a: report.consistency(),
        "misses": lambda a: report.misses(),
        "late": lambda a: report.late_season(),
        "yardstick": lambda a: downstream.report(),
        "checks": lambda a: checks.report(),
        "history": lambda a: history.save(no_log=a.no_log),
        "features": lambda a: ladder.features(refresh=True),
        "adjustment": lambda a: ceo.adjustment(),
        "fade": lambda a: ceo.fading(),
        "spotcheck": lambda a: ceo.spotcheck(),
        "runfade": lambda a: ceo.run_fade(),
    }
    p = argparse.ArgumentParser(prog="pcf.experts.dline_play.run")
    p.add_argument("step", choices=[*steps, "all"])
    p.add_argument(
        "--no-log", action="store_true", help="history only: don't log to MLflow or save outputs"
    )
    a = p.parse_args(argv)
    for name in steps if a.step == "all" else [a.step]:
        steps[name](a)


if __name__ == "__main__":
    main()
