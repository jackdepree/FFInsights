"""line-play downstream, on the yardstick (the brief's downstream test; decision 0064, call 31).

The line's ratings as they stood before each game, joined to the board's rows by the player's team
and game, scored on the passing and rushing boards (next game and rest of season) through
`score_input(copies=19)`, alone (beside the crude inputs) and beside participation and efficiency.
The columns are the pulled live rates themselves (the walk's slope only rescales them, and the
board's lasso rescales again): `lp_pass` (the line's sacks and hits over expected, rung 1),
`lp_run` (its yards before contact over expected, live) and `lp_run_prior` (last season's run
rating, rung 2's prior). Writes `downstream.txt`.
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import datetime

import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.experts.line_play import common as K
from pcf.experts.line_play import ladder as L

c = pl.col
SETS = (
    ("both ratings", ["lp_pass", "lp_run", "lp_run_prior"]),
    ("pass protection alone", ["lp_pass"]),
    ("run blocking alone", ["lp_run", "lp_run_prior"]),
)


def frame_for(rows: pl.DataFrame) -> pl.DataFrame:
    f = L.features().select(
        "game_id", "team", lp_pass="m_sh", lp_run="m_yb", lp_run_prior="prior_yb"
    )
    f = f.with_columns(c("lp_run").fill_nan(None), c("lp_pass").fill_nan(None))
    return rows.join(f, on=["game_id", "team"], how="left")


def report(
    boards=(("passing", "next"), ("rushing", "next"), ("passing", "rest"), ("rushing", "rest")),
) -> dict:
    out = K.Report("downstream")
    out("# line-play downstream: the line's ratings on the yardstick", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.", "",
        "| Board | Input | Beside | Rows | Gain (share of squared error) | 90% interval | Range score change | Copies' best | Counts |",
        "|---|---|---|---|---|---|---|---|---|")  # fmt: skip
    res = {}
    for target, horizon in boards:
        board = Y.load_board(target, horizon)
        rows = board.features.select(*board.keys, "team")
        f = frame_for(rows)
        cover = f["lp_pass"].is_not_null().mean()
        for name, cols in SETS:
            for beside in ((), ("efficiency", "participation")):
                if name != "both ratings" and beside:
                    continue
                fr = f.select(*board.keys, *cols)
                r = Y.score_input(board, fr, f"line-play {name}", beside=beside, copies=K.COPIES)
                res[(target, horizon, name, "+".join(beside) or "crude")] = r
                out(
                    f"| {target} {horizon} | {name} | {'+'.join(beside) or 'crude'} | {r['rows']:,} | {100 * r['alone']:+.2f}% | {100 * r['alone_lo']:+.2f}% to {100 * r['alone_hi']:+.2f}% | {100 * r['range_alone']:+.2f}% | {100 * r['copies_max']:+.2f}% | {r['counts']} |"
                )
        out(
            "",
            f"  {target} {horizon}: board rows with a pass rating {cover:.1%} (missing rows get the column's median)",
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
