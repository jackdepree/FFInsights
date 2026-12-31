# ruff: noqa: E501
"""war on the yardstick (charter): what its lineup projections add to the crude forecast of a team's
yards, the team's offense and the opponent's defense, VOE's beside it where the run has it (version 8
has none).

    python -m pcf.experts.war.downstream <run_id>
"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.config import get_config
from pcf.core.seal import seal
from pcf.data.gateway import END_OF_TIME, Gateway

c = pl.col
REPORT = Path(__file__).resolve().parents[4] / "projects" / "war" / "build" / "yardstick.txt"
COPIES = 19


def frame(keys: pl.DataFrame, units: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    """(board keys, the team's offense projection, the opponent's defense projection)."""
    sched = (
        Gateway().view(END_OF_TIME, "in_season", {"team_game": ("schedule",)}).table("team_game")
    )
    off = units.filter(c("side") == "o").select(
        "game_id", "team", *[c(k).alias(f"war_off_{k}") for k in cols]
    )
    de = units.filter(c("side") == "d").select(
        "game_id", opponent="team", **{f"war_oppdef_{k}": k for k in cols}
    )
    x = keys.join(sched.select("game_id", "team", "opponent"), on=["game_id", "team"], how="left")
    return (
        x.join(off, on=["game_id", "team"], how="left")
        .join(de, on=["game_id", "opponent"], how="left")
        .drop("opponent")
    )


def main(run_id: str) -> None:
    units = pl.read_parquet(get_config().zone("outputs") / "war" / run_id / "units.parquet")
    board = Y.load_board("team", "next")
    keys = board.features.select(*board.keys, *(["team"] if "team" not in board.keys else []))
    lines = []
    sets = [("gate war + rushers", ["Pg", "P820"])]
    if "Pv" in units.columns:
        sets = [("voe projection", ["Pv"]), *sets, ("voe and war", ["Pv", "Pg", "P820"])]
    for name, cols in sets:
        fr = frame(keys, units, cols)
        for beside in ((), ("elo", "efficiency")):
            r = Y.score_input(
                board,
                fr.select(*board.keys, *[k for k in fr.columns if k.startswith("war_")]),
                f"war {name}",
                beside=beside,
                copies=COPIES,
            )
            lines.append(
                f"team yards, {name}, beside {'+'.join(beside) or 'crude'} ({r['rows']:,} rows): {100 * r['alone']:+.3f}% "
                f"(90% {100 * r['alone_lo']:+.3f} to {100 * r['alone_hi']:+.3f}); copies' best {100 * r['copies_max']:+.3f}%; counts {r['counts']}"
            )
            print(lines[-1], flush=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    seal()
    main(sys.argv[1])
