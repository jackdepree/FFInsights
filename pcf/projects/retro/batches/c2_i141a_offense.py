# ruff: noqa: E501
"""Batch C2, I141a: the offense's call habits (N7's traits) on the boards they weren't built for.

The idea (IDEAS.md I141): measures we know are consistent (they repeat season to season) but that
never paid on the board they were built for may pay on another board. N7 found these repeat: pass
rate over expected, shotgun, no-huddle, fourth-down go rate over expected (r about 0.4-0.7).

Odds (Claude, before any run): part of the slice's 35% at least one of the 35 tests survives the
false-discovery control; the best gain about +0.2%.

For each team-season, from n7: d = n7.plays() then t = n7.team_traits(d) (each centred by season).
Use proe, shotgun, nohuddle, go_oe; not epa. n7.SEASONS is limited to 2015-2024 to save time. The
input on a board row: the row's own team's value from last season (season - 1). A team with no
last-season row (a renamed team): leave it missing; score_input fills the median. Boards:
Y.load_board(target, "next") for passing, rushing, receiving, qb_rushing, team. As in
n1_momentum: r = Y.score_input(board, frame, name, copies=19). Print the gain, its 90% interval,
copies_max, p and counts; gains per season into the _seasons.csv. One row per test to
c2_i141a_offense_tests.csv: card, measure, board, gain, lo, hi, copies_max, p, counts.

Pass rule: none on this card; the verdict is card I141c's.

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/c2_i141a_offense.py | Out-File -Encoding utf8 projects/retro/batches/c2_i141a_offense.txt
"""

from __future__ import annotations

import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

import polars as pl

from pcf.baselines.crude import yardstick as Y

sys.path.insert(0, str(Path(__file__).parent))
import n7  # noqa: E402

n7.SEASONS = list(range(2015, 2024 + 1))

c = pl.col
HERE = Path(__file__).parent
MEASURES = ("proe", "shotgun", "nohuddle", "go_oe")
BOARDS = ("passing", "rushing", "receiving", "qb_rushing", "team")


def pct(x: float | None) -> str:
    return "NA" if x is None or x != x else f"{100 * x:+.3f}%"


def main() -> None:
    d = n7.plays()
    t = n7.team_traits(d).select("team", "season", *MEASURES)
    print(f"team-seasons: {t.height:,}; seasons {sorted(t['season'].unique().to_list())}",
          flush=True)
    last = t.with_columns(c("season") + 1).rename(
        {m: f"prev_{m}" for m in MEASURES})
    tests, seas = [], []
    for target in BOARDS:
        board = Y.load_board(target, "next")
        rows = board.features.select(
            *list(dict.fromkeys([*board.keys, "season", "team"]))).unique()
        feats = rows.join(last, left_on=["team", "season"],
                          right_on=["team", "season"], how="left")
        for m in MEASURES:
            name = f"prev_{m}"
            med = float(feats[name].median())
            frame = feats.select(*board.keys, name)
            try:
                r = Y.score_input(board, frame, name, fill=med, copies=19)
            except Exception as e:
                print(f"  {target} {m}: ERROR {type(e).__name__}: {e}", flush=True)
                traceback.print_exc()
                tests.append({"card": "I141a", "measure": m, "board": target,
                              "gain": None, "lo": None, "hi": None,
                              "copies_max": None, "p": None, "counts": None})
                continue
            print(f"  {target} {m}: gain {pct(r['alone'])} ({pct(r['alone_lo'])} to "
                  f"{pct(r['alone_hi'])}); copies' max {pct(r['copies_max'])}; "
                  f"p {r['p']:.4f}; counts {'yes' if r['counts'] else 'no'} "
                  f"({r['rows']:,} rows)", flush=True)
            tests.append({"card": "I141a", "measure": m, "board": target,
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
    pl.DataFrame(tests).write_csv(HERE / "c2_i141a_offense_tests.csv")
    pl.DataFrame(seas).write_csv(HERE / "c2_i141a_offense_seasons.csv")


if __name__ == "__main__":
    _t0 = datetime.now(UTC)
    main()
    print(f"elapsed {(datetime.now(UTC) - _t0).total_seconds():.0f}s", flush=True)