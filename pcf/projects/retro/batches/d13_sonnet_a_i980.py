# ruff: noqa: E501, I001
"""D13 Sonnet A, I980 (added after I944's run): is the opposing defence's yards a carry already in the efficiency expert?
Run from pcf/ with PCF_DATA_DIR set and PYTHONPATH=src;projects/retro/batches."""

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d13_sonnet_a_common import LAST, COPIES, Out, c, table  # noqa: E402
from d13_sonnet_a_i944 import carries, ypc_allowed  # noqa: E402
from pcf.baselines.crude import yardstick as Y  # noqa: E402

out = Out("d13_sonnet_a_i980")
f_ = lambda x: f"{100 * x:+.2f}%"  # noqa: E731


def main() -> None:
    sched = table("team_game", ("schedule",), range(2016, LAST + 1)).select("game_id", "team", "opponent").unique()
    board = Y.load_board("rushing", "next")
    rows = board.features.select(list(dict.fromkeys([*board.keys, "season", "team"]))).unique().join(sched, on=["game_id", "team"], how="left")
    y8 = ypc_allowed(carries()).rename({"defense": "opponent"})
    ev = rows.join(y8, on=["game_id", "opponent"], how="left")
    fr = ev.select(*board.keys, "opp_ypc").with_columns(c("opp_ypc").fill_null(float(ev["opp_ypc"].median())))
    for beside in ((), ("efficiency",)):
        r = Y.score_input(board, fr, "opp_ypc", beside=beside, copies=COPIES)
        out(f"rushing board, opposing yards a carry beside {'+'.join(beside) or 'crude'}: gain {f_(r['alone'])} (90% {f_(r['alone_lo'])} to {f_(r['alone_hi'])}); copies' max {f_(r['copies_max'])}; counts {'yes' if r['counts'] else 'no'} ({r['rows']:,} rows)")
    out.save()


if __name__ == "__main__":
    main()
