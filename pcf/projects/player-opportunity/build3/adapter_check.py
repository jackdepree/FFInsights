"""The live adapter against the new saved history on played weeks: from the build's own rows, and
from rows rebuilt at participation's run moment (later games unknown, as live).

    PYTHONPATH=src uv run python projects/player-opportunity/build3/adapter_check.py <run_id>
"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

from pcf.composites.player_opportunity import build as B  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.validation.adapters import player_opportunity as A  # noqa: E402

c = pl.col
NAMES = ("mean", "q10", "q50", "q90")


def against(live: pl.DataFrame, history: pl.DataFrame) -> str:
    k = live.join(history.select(*B.KEYS, "quantity", *NAMES), on=[*B.KEYS, "quantity"],
                  how="left", suffix="_h")  # fmt: skip
    gap = max(float((k[n] - k[f"{n}_h"]).abs().max()) for n in NAMES)
    far = k.filter((c("mean") - c("mean_h")).abs() > 0.01).height
    return (
        f"{live.height:,} rows, without a history row {k['mean_h'].null_count()}, largest "
        f"difference {gap:.2e}, means off by over 0.01: {far}"
    )


def main() -> None:
    run = sys.argv[1]
    R = C.Report("adapter_check")
    R(f"player-opportunity round 3: the live adapter against the saved history, run {run}.")
    history = pl.read_parquet(
        get_config().zone("outputs") / "player-opportunity" / run / "history.parquet"
    )
    d, _ = B.rows()
    dh = B.with_team_hat(d, B.F.team_games(B.F.player_games()[1]), list(range(2014, 2025)),
                         line=False, suffix="_sat")  # fmt: skip
    for season, week in ((2022, 5), (2024, 1), (2024, 10), (2024, 17)):
        games = dh.filter((c("season") == season) & (c("week") == week))
        due = games.select("game_id").unique()
        moment = games["part_as_of"].max()
        live = A.next_game(dh.filter(c("season") <= season), season, due, moment)
        R(f"  {season} week {week}, the build's rows: {against(live, history)}")
        sunday = games.filter(c("part_as_of") == moment).select("game_id", "kickoff").unique()
        due = games.join(sunday.select("game_id"), on="game_id", how="semi").select("game_id")
        due = due.unique().with_columns(season=pl.lit(season))
        x, _, pg = A.frame_parts(season, moment, due, B.participation())
        live = A.next_game(x, season, due, moment, pg)
        R(f"  {season} week {week}, rebuilt at {moment:%a %d %b %H:%M}: {against(live, history)}")
    R.save()


if __name__ == "__main__":
    main()
