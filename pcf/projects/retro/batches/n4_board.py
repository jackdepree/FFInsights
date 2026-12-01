# ruff: noqa: E501
"""Night batch N4, I68: a new starting QB's first games on the yardstick's passing board (next game,
2019-2024). Odds and pass rule in N4.md (commit 81d5e9e), written before this ran.

Saturday-known inputs only (the change game itself is invisible on Saturday: who starts is not on
the board until the game): per passer row, from the team's starters through its last game,
- `i68_run`: his run of consecutive starts for the team through its last game (0 if he did not
  start it), capped at 8;
- `i68_new`: he started the last game, and his run began after an in-season change and is 1-4
  starts long (this game would be games 2-5 of the change).
Scored beside participation and against the crude forecast alone, 19 copies (the yardstick's rule),
on every row and on the `i68_new` rows; 2018 as the earlier season (W14). Gains per season to
`n4_board_seasons.csv`.

Run from pcf/:  python projects/retro/batches/n4_board.py > projects/retro/batches/n4_board.txt
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import polars as pl

from pcf.baselines.crude import yardstick as Y

sys.path.insert(0, str(Path(__file__).parent))
import n4_common as N  # noqa: E402
from n12_common import board_seasons  # noqa: E402

c = pl.col


def inputs(board) -> pl.DataFrame:
    ev = N.events(N.gateway().source).sort("team", "season", "week")
    ev = ev.with_columns(run=pl.coalesce("since_qb", "game_no"), mid=c("since_qb").is_not_null())
    ev = ev.with_columns(
        last_qb=c("qb_id").shift(1).over("team", "season"),
        last_run=c("run").shift(1).over("team", "season"),
        last_mid=c("mid").shift(1).over("team", "season"),
    ).select("game_id", "team", "last_qb", "last_run", "last_mid")
    f = board.features.select(*board.keys, "team").join(ev, on=["game_id", "team"], how="left")
    me = c("gsis_id") == c("last_qb")
    f = f.with_columns(
        i68_run=pl.when(me).then(pl.min_horizontal(c("last_run"), pl.lit(8))).otherwise(0).fill_null(0).cast(pl.Float64),
        i68_new=(me & c("last_mid") & (c("last_run") <= 4)).fill_null(False).cast(pl.Float64),
    )
    return f.select(*board.keys, "i68_run", "i68_new")


def main() -> None:
    board = Y.load_board("passing", "next")
    f = inputs(board)
    new_rows = f.filter(c("i68_new") == 1).select(board.keys)
    print(f"I68 on the passing board, next game: {f.height:,} rows, {new_rows.height} in games 2-5 after an in-season change (Saturday-known)\n")
    crude = board.forecast(()).select(*board.keys, "y", "mean")
    m = crude.join(new_rows, on=board.keys).drop_nulls("y")
    print(f"  the crude forecast's miss on those rows: {float((m['y'] - m['mean']).mean()):+.1f} yards ({m.height} rows scored)")
    for lab, rows in (("every row", None), ("games 2-5 after the change", new_rows)):
        r = Y.score_input(board, f, f"I68, {lab}", fill=0.0, rows=rows, beside=("participation",), copies=19, seed=2026)
        a = Y.score_input(board, f, f"I68 crude alone, {lab}", fill=0.0, rows=rows)
        early = dataclasses.replace(board, test=[st.index for st in board.steps if st.season == 2018], preds={})
        e = Y.score_input(early, f, f"I68 2018, {lab}", fill=0.0, rows=rows, beside=("participation",))
        print(f"- {lab}: beside participation {N.pct(r['alone'])} (90% {N.pct(r['alone_lo'])} to {N.pct(r['alone_hi'])}); copies' best {N.pct(r['copies_max'])}; counts {r['counts']}", flush=True)
        print(f"    crude alone {N.pct(a['alone'])} (90% {N.pct(a['alone_lo'])} to {N.pct(a['alone_hi'])}); 2018 beside participation {N.pct(e['alone'])} (90% {N.pct(e['alone_lo'])} to {N.pct(e['alone_hi'])}); range score {N.pct(r['range_alone'])}", flush=True)
    bs = board_seasons(board, f, fill=0.0, beside=("participation",))
    print("    by season (every row): " + ", ".join(f"{s} {N.pct(v)}" for s, v in bs.items()), flush=True)
    pl.DataFrame([{"idea": "I68", "board": "passing", "season": s, "gain_pct": 100 * v} for s, v in bs.items()]).write_csv(N.OUT / "n4_board_seasons.csv")


if __name__ == "__main__":
    main()
