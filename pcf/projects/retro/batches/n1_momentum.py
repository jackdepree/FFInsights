# ruff: noqa: E501
"""Night batch N1, participation v2: I191, usage momentum within a season.

The input: the least-squares slope of a player's snap share over his last 6 games this season
before the row's game (3 or more games; else 0), share per game. Each of those games' snap counts
is known the day after it, so all are known at the board's Saturday moment. On the yardstick's
saved rest-of-season boards, receiving and rushing (crude-forecaster; scored 2019-2024, the
boards' own test seasons), beside participation (its share and rest-of-season columns are already
on the board: the obvious input), through `yardstick.score_input` with 19 copies shuffled within
each week. The earlier-seasons check (W14): the same score with 2018 as the test season (the
boards start in 2016, so 2018 is the first with two training seasons). Gains per season (W13):
`n1_momentum_seasons.csv`. The 2025 vault is never read.

Odds are the row's own (IDEAS.md): Claude 2026-11-26, before any test: 30% it counts on at least
one board; 0.1-0.4% if so.
Pass rule, written before the run (2026-11-28), the yardstick's own: it counts on a board when
the gain's 90% interval is above 0 and the gain beats all 19 copies, beside participation.
Graduates if it counts on receiving or rushing, rest of season.

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n1_momentum.py > projects/retro/batches/n1_momentum.txt
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.data.tables.store import load
from pcf.experts.participation.common import known_shares

c = pl.col
HERE = Path(__file__).parent
KEYS = ["gsis_id", "game_id"]


def slope6(ys: list[float]) -> float:
    if ys is None or len(ys) < 3:
        return 0.0
    return float(np.polyfit(np.arange(len(ys), dtype=float), np.asarray(ys, dtype=float), 1)[0])


def momentum(seasons: list[int]) -> pl.DataFrame:
    """Each spine player-game: the slope of his share over his previous 6 known games this season."""
    pg = load("player_game", parts=["roster", "game_status", "snaps"], seasons=seasons)
    k = known_shares(pg).sort("gsis_id", "season", "week")
    k = k.with_columns(idx=pl.int_range(pl.len()).over("gsis_id", "season"))
    prev = k.select("gsis_id", "season", "idx", "share")
    rows = pg.select("gsis_id", "game_id", "season", "week")
    # the games before each row's week, this season, the last 6
    j = rows.join(k.select("gsis_id", "season", w2="week", share="share"), on=["gsis_id", "season"], how="inner").filter(c("w2") < c("week"))
    j = j.sort("gsis_id", "game_id", "w2").group_by(KEYS).agg(ys=c("share").tail(6))
    del prev
    return j.with_columns(momentum6=c("ys").map_elements(lambda v: slope6(list(v)), return_dtype=pl.Float64)).select(*KEYS, "momentum6")


def pct(x: float) -> str:
    return f"{100 * x:+.3f}%"


def main() -> None:
    out = []
    for target in ("receiving", "rushing"):
        board = Y.load_board(target, "rest")
        seasons = sorted(board.features["season"].unique().to_list())
        mom = momentum(seasons)
        frame = board.features.select(KEYS).unique().join(mom, on=KEYS, how="left").with_columns(c("momentum6").fill_null(0.0))
        print(f"\n== {target}, rest of season: rows {frame.height:,}; momentum6 mean {frame['momentum6'].mean():+.4f}, sd {frame['momentum6'].std():.4f}", flush=True)
        r = Y.score_input(board, frame, "momentum6", fill=0.0, beside=("participation",), copies=19)
        print(f"  2019-2024, beside {r['beside']}: rows {r['rows']:,}: gain {pct(r['alone'])} ({pct(r['alone_lo'])} to {pct(r['alone_hi'])}); range score {pct(r['range_alone'])} ({pct(r['range_lo'])} to {pct(r['range_hi'])}); copies' max {pct(r['copies_max'])}; counts {'yes' if r['counts'] else 'no'}", flush=True)
        out.append({"target": target, "window": "2019-2024", **{k: r[k] for k in ("alone", "alone_lo", "alone_hi", "range_alone", "rows")}, "copies_max": r["copies_max"], "counts": r["counts"]})
        r0 = Y.score_input(board, frame, "momentum6", fill=0.0, copies=0)
        print(f"  2019-2024, crude alone: gain {pct(r0['alone'])} ({pct(r0['alone_lo'])} to {pct(r0['alone_hi'])})", flush=True)
        for s in range(2019, 2025):
            rows = board.features.filter(c("season") == s).select(KEYS)
            rs = Y.score_input(board, frame, "momentum6", fill=0.0, rows=rows, beside=("participation",))
            out.append({"target": target, "window": str(s), **{k: rs[k] for k in ("alone", "alone_lo", "alone_hi", "range_alone", "rows")}, "copies_max": None, "counts": None})
            print(f"  {s}: gain {pct(rs['alone'])} ({pct(rs['alone_lo'])} to {pct(rs['alone_hi'])}); {rs['rows']:,} rows", flush=True)
        early = dataclasses.replace(board, test=[st.index for st in board.steps if st.season == 2018], preds={})
        re = Y.score_input(early, frame, "momentum6", fill=0.0, beside=("participation",), copies=19)
        print(f"  2018 (earlier seasons), beside participation: gain {pct(re['alone'])} ({pct(re['alone_lo'])} to {pct(re['alone_hi'])}); copies' max {pct(re['copies_max'])}; counts {'yes' if re['counts'] else 'no'}", flush=True)
        out.append({"target": target, "window": "2018", **{k: re[k] for k in ("alone", "alone_lo", "alone_hi", "range_alone", "rows")}, "copies_max": re["copies_max"], "counts": re["counts"]})
    pl.DataFrame(out).write_csv(HERE / "n1_momentum_seasons.csv")


if __name__ == "__main__":
    main()
