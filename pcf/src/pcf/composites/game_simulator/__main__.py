"""The simulator's commands:

    python -m pcf.composites.game_simulator build
    python -m pcf.composites.game_simulator run WINDOW SPEC [SPEC ...] [--seeds 0,1,2,3,4] [--versions clean,turnovers]
    python -m pcf.composites.game_simulator fromhere --season 2024 --home KC --away BUF --half 2 --clock 120 --off home --down 3 --togo 7 --yl 45 --score 17,20 --timeouts 2,1
    python -m pcf.composites.game_simulator games --season 2024 --n 5
    python -m pcf.composites.game_simulator vault --the-ceo-says-open   # opens 2025, once

WINDOW is build (2012-2018), fresh (2006-2011), final (2019-2024) or all. See `harness` for SPEC."""

# ruff: noqa: E501

from __future__ import annotations

import argparse
import sys

from pcf.composites.game_simulator import harness, store


def main(argv: list[str] | None = None) -> None:
    from pcf.composites.game_simulator import commands

    p = argparse.ArgumentParser(prog="game-simulator")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    r = sub.add_parser("run")
    r.add_argument("window", choices=list(harness.WINDOWS)[:-1])
    r.add_argument("specs", nargs="+")
    r.add_argument("--seeds", default="0")
    r.add_argument("--versions", default="clean")
    r.add_argument("--workers", type=int, default=5)
    f = sub.add_parser("fromhere")
    commands.fromhere_args(f)
    g = sub.add_parser("games")
    g.add_argument("--season", type=int, default=2024)
    g.add_argument("--n", type=int, default=5)
    g.add_argument("--seed", type=int, default=20261226)
    v = sub.add_parser("vault")
    v.add_argument("--the-ceo-says-open", action="store_true")
    a = p.parse_args(argv)

    if a.cmd == "build":
        d = store.build()
        print(d.records.height, "records;", d.games.height, "games")
    elif a.cmd == "run":
        seeds = [int(x) for x in a.seeds.split(",")]
        harness.run(a.specs, harness.WINDOWS[a.window], a.versions.split(","), seeds, a.workers)
        print(harness.show([harness.score(a.window, s, seeds) for s in a.specs]))
    elif a.cmd == "fromhere":
        commands.fromhere_cmd(a)
    elif a.cmd == "games":
        print(commands.games_cmd(a.season, a.n, a.seed))
    else:
        commands.vault_cmd(a.the_ceo_says_open)


if __name__ == "__main__":
    main(sys.argv[1:])
