"""dline-play downstream, on the yardstick (the brief's downstream test; decision 0065, call 35).

The front's ratings as they stood before each game, joined to the board's rows by the player's team
and game (each row's defense is that game's opponent), scored on the passing and rushing boards
(next game) through `score_input(copies=19)`, alone (beside the crude inputs) and beside
participation and efficiency. The columns are the pulled live effects: `dp_pass` (the defense's
sacks and hits allowed over expected), `dp_run` (its stuffs) and `dp_run_prior` (last season's run
rating). Writes `downstream.txt`.
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import datetime

import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.experts.dline_play import common as K
from pcf.experts.dline_play import ladder as L

c = pl.col
SETS = (
    ("both ratings", ["dp_pass", "dp_run", "dp_run_prior"]),
    ("pass rush alone", ["dp_pass"]),
    ("run defense alone", ["dp_run", "dp_run_prior"]),
)


def frame_for(rows: pl.DataFrame) -> pl.DataFrame:
    f = L.features().select(
        "game_id", "team", dp_pass="d_sh", dp_run="d_st", dp_run_prior="prior_st"
    )
    return rows.join(f, on=["game_id", "team"], how="left")


def report(boards=(("passing", "next"), ("rushing", "next"))) -> dict:
    out = K.Report("downstream")
    out("# dline-play downstream: the front's ratings on the yardstick (the opposing players' yards)", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.", "",
        "| Board | Input | Beside | Rows | Gain (share of squared error) | 90% interval | Range score change | Copies' best | Counts |",
        "|---|---|---|---|---|---|---|---|---|")  # fmt: skip
    res = {}
    for target, horizon in boards:
        board = Y.load_board(target, horizon)
        f = frame_for(board.features.select(*board.keys, "team"))
        cover = f["dp_pass"].is_not_null().mean()
        for name, cols in SETS:
            for beside in ((), ("efficiency", "participation")):
                if name != "both ratings" and beside:
                    continue
                r = Y.score_input(
                    board,
                    f.select(*board.keys, *cols),
                    f"dline-play {name}",
                    beside=beside,
                    copies=K.COPIES,
                )
                res[(target, horizon, name, "+".join(beside) or "crude")] = r
                out(
                    f"| {target} {horizon} | {name} | {'+'.join(beside) or 'crude'} | {r['rows']:,} | {100 * r['alone']:+.2f}% | {100 * r['alone_lo']:+.2f}% to {100 * r['alone_hi']:+.2f}% | {100 * r['range_alone']:+.2f}% | {100 * r['copies_max']:+.2f}% | {r['counts']} |"
                )
        out(
            "",
            f"  {target} {horizon}: board rows with a front rating {cover:.1%} (missing rows get the column's median)",
            "",
        )
    out(f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    K.save_verdicts(
        {
            "downstream": {
                "|".join(k): {a: b for a, b in v.items() if isinstance(b, (int, float, bool))}
                for k, v in res.items()
            }
        }
    )
    return res
