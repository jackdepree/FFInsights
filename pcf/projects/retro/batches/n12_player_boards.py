# ruff: noqa: E501
"""Night batch N12, environment v2: I215, the play-mix tax on the player yards boards
(environment#F157: the team yards board took +2.16%).

The four play-mix taxes (environment's linear rung for dropbacks, runs, pass rate over expected
and yards a play, the whole tax, fit walk-forward on every earlier season), joined to each player
row by its game and team, as inputs to the yardstick's passing, rushing and receiving boards, next
game (2019-2024). Scored beside participation (the boards' usual company, `beside=("participation",)`)
and against the crude forecast alone, 19 copies (the taxes shuffled together within each week,
`score_input`'s null). The earlier season (2018, W14) beside participation.

Discovery only. Gains per season (W13) to `n12_player_boards_seasons.csv`. The 2025 vault is never read.

Odds (the row's, written 2026-11-27 before any test; not changed here): 60% it counts on passing;
45% on rushing; 35% on receiving; +0.2-0.8% where it counts.

Pass rule (written before the run, 2026-11-29): the tax **counts** on a board if, beside
participation, its 90% interval clears 0 and it beats all 19 copies (the yardstick's rule). I215
graduates for each board where it counts. The size is scored on the boards that count. A board
that counts but whose 2018 interval sits below 0 is flagged (W14 as amended).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n12_player_boards.py > projects/retro/batches/n12_player_boards.txt
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import polars as pl
from n12_common import TEST, base_cols, board_seasons, load, mix_rows, pct

from pcf.baselines.crude import yardstick as Y
from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.experts.environment import steps as S

c = pl.col
OUT = Path(__file__).with_name("n12_player_boards_seasons.csv")
BOARDS = ("passing", "rushing", "receiving")
ODDS = {"passing": 0.60, "rushing": 0.45, "receiving": 0.35}


def taxes(t: pl.DataFrame) -> pl.DataFrame:
    frame = None
    for o in D.MIX:
        x = mix_rows(t, o)
        w = L.walk(x, o, [*base_cols(o), *D.TEAM_X], TEST, tax_cols=list(D.TEAM_X))
        w = w.select("game_id", "team", c("tax").alias(f"env_{o}_tax"))
        frame = w if frame is None else frame.join(w, on=["game_id", "team"], how="full", coalesce=True)
    return frame


def main() -> None:
    _, t = load()
    tx = taxes(t)
    per = []
    print("I215: the four play-mix taxes on the player yards boards, next game (2019-2024), beside participation\n")
    res = {}
    for name in BOARDS:
        board = Y.load_board(name, "next")
        f = board.features.select(*board.keys, "team").join(tx, on=["game_id", "team"], how="left").drop("team")
        cover = f.drop_nulls("env_runs_tax").height / f.height
        r = Y.score_input(board, f, "environment tax", fill=0.0, beside=("participation",), copies=S.COPIES, seed=2026)
        a = Y.score_input(board, f, "environment tax, crude alone", fill=0.0)
        early = dataclasses.replace(board, test=[st.index for st in board.steps if st.season == 2018], preds={})
        e = Y.score_input(early, f, "environment tax 2018", fill=0.0, beside=("participation",))
        res[name] = r
        flag = "  EARLIER REVERSES" if r["counts"] and e["alone_hi"] < 0 else ""
        print(f"- {name} ({f.height:,} rows, {100 * cover:.0f}% with a tax): beside participation {pct(r['alone'])} (90%: {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}{'  COUNTS' if r['counts'] else ''}{flag}", flush=True)
        print(f"    beside the crude inputs alone {pct(a['alone'])} (90%: {pct(a['alone_lo'])} to {pct(a['alone_hi'])}); 2018 beside participation {pct(e['alone'])} (90%: {pct(e['alone_lo'])} to {pct(e['alone_hi'])}); range score {pct(r['range_alone'])}", flush=True)
        bs = board_seasons(board, f, fill=0.0, beside=("participation",))
        print("    by season: " + ", ".join(f"{s} {pct(v)}" for s, v in bs.items()), flush=True)
        for s, v in bs.items():
            per.append({"board": name, "season": s, "gain": v})
    pl.DataFrame(per).write_csv(OUT)
    print("\n== counts: " + ", ".join(f"{n} {res[n]['counts']} (odds {ODDS[n]:.0%})" for n in BOARDS))


if __name__ == "__main__":
    main()
