# ruff: noqa: E501
"""player-opportunity's build: the backlog on the yardstick's boards, and one yardstick row fixed.
Odds in build/ODDS.md, written before this ran.

- I246: qb-talent's v2 next-game forecast (EPA a dropback, rung 2, saved walk-forward history) on
  the passing board, next game, beside participation; 19 copies; by season; 2018 (W14).
- I191: N1's usage momentum (the slope of his snap share over his last 6 games this season) on the
  rushing rest-of-season board, beside participation and beside participation plus rung 1's
  carries a snap (does the per-snap rate already carry it?); 19 copies; by season; 2018.
- The yardstick's "rung 2 beside the per-snap rate" row, done by hand: `score_input` can't put a
  frame column in both forecasts, so the first run scored rung 2 beside participation only (its
  row equals the row above). Here both forecasts carry the per-snap rate.

Run from pcf/:  python projects/player-opportunity/build/backlog_boards.py > projects/player-opportunity/build/backlog_boards.txt
"""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.config import get_config

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "retro" / "batches"))
import yardstick as YS  # noqa: E402

c = pl.col
SEED = get_config().seed
QBT = Path(get_config().data_dir) / "outputs" / "qb-talent" / "talent" / "cfa68589a8f64f238f565524d81c34f5" / "history.parquet"
ROWS: list[dict] = []


def pct(x):
    return f"{100 * x:+.2f}%"


def early_of(board):
    return dataclasses.replace(board, test=[st.index for st in board.steps if st.season == 2018], preds={})


def line(lab, r, e, per):
    return (f"  {lab:58s}: {pct(r['alone'])} (90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}; "
            f"range {r['verdict']}; 2018 {pct(e['alone'])} ({pct(e['alone_lo'])} to {pct(e['alone_hi'])}) [{' '.join(f'{s % 100:02d}:{100 * v:+.2f}' for s, v in per.items())}]")


def by_hand(board, base_cols, new_cols, feats, beside, seed, draws=1000):
    """Both forecasts carry `base_cols`; the new one adds `new_cols`. Team-seasons resampled as
    `score_input` does (its clusters), and per season."""
    added = tuple(sorted(beside))
    a = board.forecast(added, extra=base_cols, feats=feats).select(*board.keys, "season", "y", base="mean")
    b = board.forecast(added, extra=[*base_cols, *new_cols], feats=feats).select(*board.keys, "mean")
    d = a.join(b, on=board.keys).drop_nulls(["y", "mean", "base"]).join(board.features.select(*board.keys, "team"), on=board.keys)
    d = d.with_columns(cl=c("team") + c("season").cast(pl.String), ea=(c("mean") - c("y")) ** 2, eb=(c("base") - c("y")) ** 2)
    g = d.group_by("cl").agg(c("ea").sum(), c("eb").sum()).sort("cl")
    ea, eb = g["ea"].to_numpy(), g["eb"].to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(ea), (draws, len(ea)))
    bs = 1 - ea[idx].sum(1) / eb[idx].sum(1)
    per = d.group_by("season").agg(g=1 - c("ea").sum() / c("eb").sum()).sort("season")
    return float(1 - ea.sum() / eb.sum()), float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95)), dict(zip(per["season"].to_list(), per["g"].to_list(), strict=True))


def main() -> None:
    played = Y.played_rows()
    d = pl.read_parquet(F.cache_dir() / "rows_hat.parquet")
    picks = json.loads((F.cache_dir() / "picks.json").read_text(encoding="utf-8"))
    pk = picks["rung1"][str(B.TEST[0])]
    ps = YS.per_snap(d, pk)
    sat = YS.walk_preds(d, pk, "_sat")
    p = d.select(*B.KEYS, p_use=c("p_snap").fill_null(c("p_si")))

    # ------------------------------------------------ the yardstick row, by hand
    print("== Rung 2's Saturday form beside participation and rung 1's per-snap rate (both forecasts carry the rate), next game")
    for target, side, rate in (("receiving", "targets", "tps"), ("rushing", "carries", "cps")):
        board = Y.load_board(target, "next")
        fr = ps.select(*B.KEYS, c(rate).alias(f"po_{rate}")).join(sat.join(p, on=B.KEYS).select(*B.KEYS, (c(f"{side}_pred") * c("p_use")).alias(f"po_r2s_{side}")), on=B.KEYS, how="full", coalesce=True)
        cols = [f"po_{rate}", f"po_r2s_{side}"]
        feats = board.features.join(fr, on=board.keys, how="left").with_columns(c(k).fill_null(c(k).median()) for k in cols)
        g, lo, hi, per = by_hand(board, [f"po_{rate}"], [f"po_r2s_{side}"], feats, ("participation",), SEED)
        print(f"  {target:9s}: + rung 2 Saturday {side}: {pct(g)} (90% {pct(lo)} to {pct(hi)}) [{' '.join(f'{s % 100:02d}:{100 * v:+.2f}' for s, v in per.items())}]", flush=True)
        for s, v in per.items():
            ROWS.append({"idea": "B3 rung 2 beside the per-snap rate", "board": target, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g, "lo_pct": 100 * lo, "hi_pct": 100 * hi})

    # ------------------------------------------------ I246
    print("\n== I246: qb-talent v2's next-game EPA a dropback (rung 2, saved history) on the passing board, next game")
    board = Y.load_board("passing", "next")
    q = pl.read_parquet(QBT).filter(c("quantity") == "next_game_epa_per_dropback_rung2").select("gsis_id", "game_id", c("mean").alias("qbt_epa_db"), "as_of")
    fr = board.features.select(*board.keys, "as_of").join(q, on=board.keys, how="left")
    late = fr.filter(c("as_of_right") > c("as_of")).height if "as_of_right" in fr.columns else 0
    fr = fr.select(*board.keys, "qbt_epa_db")
    cover = fr.drop_nulls("qbt_epa_db").height / fr.height
    chk = Y.coverage_check(board, fr, played)
    print(f"  rows {fr.height:,}, {100 * cover:.0f}% with a forecast; made after the board's moment: {late}; coverage played/not {list(chk['columns'].values())[0][0]:.3f}/{list(chk['columns'].values())[0][1]:.3f}, leak {chk['leak']}")
    for beside in ((), ("participation",)):
        lab = "+".join(beside) or "crude"
        r = Y.score_input(board, fr, "I246", beside=beside, copies=19, seed=SEED, played=played, allow_leak=True)
        e = Y.score_input(early_of(board), fr, "I246 2018", beside=beside)
        per = YS.board_seasons(board, fr, beside)
        print(line(f"passing beside {lab}", r, e, per), flush=True)
        for s, v in per.items():
            ROWS.append({"idea": f"I246 beside {lab}", "board": "passing", "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * r["alone"], "lo_pct": 100 * r["alone_lo"], "hi_pct": 100 * r["alone_hi"], "copies_max_pct": 100 * r["copies_max"], "counts": r["counts"]})

    # ------------------------------------------------ I191
    print("\n== I191: usage momentum (N1's momentum6) on the rushing rest-of-season board")
    import n1_momentum as N1

    board = Y.load_board("rushing", "rest")
    seasons = sorted(board.features["season"].unique().to_list())
    mom = N1.momentum(seasons)
    fr = board.features.select(board.keys).unique().join(mom, on=board.keys, how="left").with_columns(c("momentum6").fill_null(0.0))
    r = Y.score_input(board, fr, "I191", beside=("participation",), copies=19, seed=SEED)
    e = Y.score_input(early_of(board), fr, "I191 2018", beside=("participation",))
    per = YS.board_seasons(board, fr, ("participation",))
    print(line("rushing rest beside participation", r, e, per), flush=True)
    for s, v in per.items():
        ROWS.append({"idea": "I191 beside participation", "board": "rushing rest", "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * r["alone"], "lo_pct": 100 * r["alone_lo"], "hi_pct": 100 * r["alone_hi"], "copies_max_pct": 100 * r["copies_max"], "counts": r["counts"]})
    both = ps.select(*B.KEYS, c("cps").alias("po_cps")).join(fr, on=B.KEYS, how="right")
    feats = board.features.join(both, on=board.keys, how="left").with_columns(c("po_cps").fill_null(c("po_cps").median()), c("momentum6").fill_null(0.0))
    g, lo, hi, per = by_hand(board, ["po_cps"], ["momentum6"], feats, ("participation",), SEED)
    print(f"  {'rushing rest beside participation + rung 1 carries a snap':58s}: {pct(g)} (90% {pct(lo)} to {pct(hi)}) [{' '.join(f'{s % 100:02d}:{100 * v:+.2f}' for s, v in per.items())}]", flush=True)
    for s, v in per.items():
        ROWS.append({"idea": "I191 beside participation + per-snap", "board": "rushing rest", "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g, "lo_pct": 100 * lo, "hi_pct": 100 * hi})
    pl.DataFrame(ROWS).write_csv(HERE / "backlog_boards_seasons.csv")


if __name__ == "__main__":
    main()
