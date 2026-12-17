"""Step 2: rebuild only `team_game.tendencies` (now over `pcf_xpass`) in this worktree's data copy,
then compare the next game's pass rate with each season-to-date pass rate over expected.

    python projects/expectation-audit/build/step2.py rebuild
"""

from __future__ import annotations

import polars as pl

from pcf.core.seal import seal

seal()

import importlib  # noqa: E402
from pcf.data.tables.frames import on_spine  # noqa: E402
from pcf.data.tables.store import read_part, write_parts  # noqa: E402
from pcf.data.tables.tendencies import tendency_rows  # noqa: E402
from pcf.data.timeline import calendar, known_at  # noqa: E402

c = pl.col
# `pcf.data.tables.build` the module: the package also exports a function of that name
build = importlib.import_module("pcf.data.tables.build")


def rebuild() -> None:
    cal = calendar(build._schedules())
    seasons = [s for s in sorted(build.local_seasons("pbp")) if s <= 2024]
    spine = read_part("team_game", "schedule", seasons).collect()
    rows = pl.concat([tendency_rows(build.pbp_with_xpass(s)) for s in seasons])
    part = on_spine(
        known_at("pbp", rows, cal), spine, ["game_id", "team"], "team_game.tendencies"
    )
    write_parts({"tendencies": part}, "team_game", seasons)
    print("rebuilt", part.height, part["neutral_pass_oe"].mean())


if __name__ == "__main__":
    rebuild()
