"""game-replay's build, step by step: `python -m pcf.experts.game_replay.run <step>` (decision 0069).

Steps: data (the cached gateway reads), sims (rungs 1, 2 and 4's replays, 1,000 runs, 2007-2024),
copies (the 19 shuffled copies of the best replay rung), report (the ladder, calibration, copies,
the market, gains per season, the earlier seasons), chances (B7), checks (leakage), history (the
walk-forward outputs and the MLflow attempt), all (every step in order).
"""

# ruff: noqa: E501
from __future__ import annotations

import argparse
import time


def sims() -> None:
    from pcf.experts.game_replay import ladder as L

    for rung in ("plain", "situation", "coach", "coach_bins", "coach:plain", "coach_bins:plain"):
        t = time.time()
        k, d = L.simulate(rung)
        L.save_draws(rung.replace(":", "_"), k, d)
        print(
            f"{rung}: {k.height} games x {d.shape[-1]} runs in {time.time() - t:.0f} s", flush=True
        )


def copies() -> None:
    from pcf.experts.game_replay import ladder as L
    from pcf.experts.game_replay import report as R

    base = R.best_replay()
    for i in range(L.COPIES):
        t = time.time()
        k, d = L.simulate(base, copy=i)
        L.save_draws(f"copy{i}", k, d)
        print(f"copy {i} of {base}: {time.time() - t:.0f} s", flush=True)


def main(argv: list[str] | None = None) -> None:
    from pcf.experts.game_replay import checks, data, history, report

    steps = {
        "data": lambda a: data.build(refresh=True),
        "sims": lambda a: sims(),
        "copies": lambda a: copies(),
        "report": lambda a: report.ladder_report(),
        "chances": lambda a: report.chances(),
        "copiesreport": lambda a: report.copies_report(),
        "checks": lambda a: checks.report(),
        "history": lambda a: history.save(no_log=a.no_log),
    }
    p = argparse.ArgumentParser(prog="pcf.experts.game_replay.run")
    p.add_argument("step", choices=[*steps, "all"])
    p.add_argument(
        "--no-log", action="store_true", help="history only: don't log to MLflow or save outputs"
    )
    a = p.parse_args(argv)
    for name in steps if a.step == "all" else [a.step]:
        steps[name](a)


if __name__ == "__main__":
    main()
