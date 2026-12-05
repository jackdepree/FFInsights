# ruff: noqa: E501
"""Batch C2, I141b: the opponent's five defensive calls on the player boards.

The idea (IDEAS.md I141): measures we know are consistent (they repeat season to season) but that
never paid on the board they were built for may pay on another board. N7's schemes-v2 charted
table gives a defense's five calls over the usual (r 0.46-0.53).

Odds (Claude, before any run): part of the slice's 35% at least one of the 35 tests survives the
false-discovery control; the best gain about +0.2%.

The measures: a defense's five calls over the usual, per team-season, from schemes-v2's charted
table: load("team_season", parts=["charted"], seasons=list(range(2016, 2025))) (the same columns
N7's i71 uses: def_box_oe, def_blitz_rate_oe, def_rushers_oe, def_man_rate_oe, def_two_high_rate_oe;
from pcf.data.tables.store import load). The input on a board row: the value of the opponent in
that row's game, from last season (season - 1) -- the opponent as in n7's i71 (the team_game
schedule's opponent column). Boards: Y.load_board(target, "next") for passing, rushing, receiving
(not team: N7 already tested it there). As in n1_momentum: r = Y.score_input(board, frame, name,
copies=19). Print the gain, its 90% interval, copies_max, p and counts; gains per season into the
_seasons.csv. One row per test to c2_i141b_defense_tests.csv: card, measure, board, gain, lo, hi,
copies_max, p, counts.

Pass rule: none on this card; the verdict is card I141c's.

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/c2_i141b_defense.py | Out-File -Encoding utf8 projects/retro/batches/c2_i141b_defense.txt
"""

from __future__ import annotations

import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.data.tables.store import load

sys.path.insert(0, str(Path(__file__).parent))
import n7  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
MEASURES = ("def_box_oe", "def_blitz_rate_oe", "def_rushers_oe",
            "def_man_rate_oe", "def_two_high_rate_oe")
BOARDS = ("passing", "rushing", "receiving")


def pct(x: float | None) -> str:
    return "NA" if x is None or x != x else f"{100 * x:+.3f}%"


def main() -> None:
    ch = load("team_season", parts=["charted"], seasons=list(range(2016, 2024 + 1)))
    miss = [m for m in MEASURES if m not in ch.columns]
    if miss:
        print(f"BLOCKED: charted table lacks {miss}; columns: {ch.columns}", flush=True)
        return
    ch = ch.select("team", "season", *MEASURES)
    print(f"team-seasons: {ch.height:,}; seasons {sorted(ch['season'].unique().to_list())}",
          flush=True)
    last = ch.with_columns(c("season") + 1).rename({m: f"prev_{m}" for m in MEASURES})
    sched = load("team_game", parts=["schedule"], seasons=list(range(2016, 2024 + 1)))
    sched = sched.select("game_id", "team", "opponent").unique()
    tests, seas = [], []
    for target in BOARDS:
        board = Y.load_board(target, "next")
        rows = board.features.select(*board.keys, "season", "team").unique()
        rows = rows.join(sched, on=["game_id", "team"], how="left")
        feats = rows.join(last.rename({"team": "opponent"}),
                          left_on=["opponent", "season"],
                          right_on=["opponent", "season"], how="left")
        for m in MEASURES:
            name = f"prev_{m}"
            med = float(feats[name].median())
            frame = feats.select(*board.keys, name)
            try:
                r = Y.score_input(board, frame, name, fill=med, copies=19)
            except Exception as e:
                print(f"  {target} {m}: ERROR {type(e).__name__}: {e}", flush=True)
                traceback.print_exc()
                tests.append({"card": "I141b", "measure": m, "board": target,
                              "gain": None, "lo": None, "hi": None,
                              "copies_max": None, "p": None, "counts": None})
                continue
            print(f"  {target} {m}: gain {pct(r['alone'])} ({pct(r['alone_lo'])} to "
                  f"{pct(r['alone_hi'])}); copies' max {pct(r['copies_max'])}; "
                  f"p {r['p']:.4f}; counts {'yes' if r['counts'] else 'no'} "
                  f"({r['rows']:,} rows)", flush=True)
            tests.append({"card": "I141b", "measure": m, "board": target,
                          "gain": r["alone"], "lo": r["alone_lo"], "hi": r["alone_hi"],
                          "copies_max": r["copies_max"], "p": r["p"],
                          "counts": r["counts"]})
            for s in sorted(board.features["season"].unique().to_list()):
                if s < 2019:
                    continue
                srows = board.features.filter(c("season") == s).select(*board.keys)
                rs = Y.score_input(board, frame, name, fill=med, rows=srows)
                seas.append({"measure": m, "board": target, "window": str(s),
                             **{k: rs[k] for k in ("alone", "alone_lo", "alone_hi",
                                                   "range_alone", "rows")}})
                print(f"    {s}: gain {pct(rs['alone'])} ({pct(rs['alone_lo'])} to "
                      f"{pct(rs['alone_hi'])}); {rs['rows']:,} rows", flush=True)
    pl.DataFrame(tests).write_csv(HERE / "c2_i141b_defense_tests.csv")
    pl.DataFrame(seas).write_csv(HERE / "c2_i141b_defense_seasons.csv")


if __name__ == "__main__":
    _t0 = datetime.now(UTC)
    main()
    print(f"elapsed {(datetime.now(UTC) - _t0).total_seconds():.0f}s", flush=True)