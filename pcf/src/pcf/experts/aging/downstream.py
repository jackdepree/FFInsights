"""Aging downstream, on the yardstick (the brief's downstream test; decision 0056, call 30).

Next season's touch share (the shipped rung's spike mean, `next_share`'s `mean`, made on 1 March
from seasons before the target season: aging's walk-forward history, rule e) joined to the crude
forecaster's rest-of-season boards (receiving, rushing) by player and season, scored beside
participation on weeks 1-4 (the brief's bet: about +0.3%, 80% between 0 and +1%) and on every week,
against 19 copies shuffled within each week (`score_input(copies=19)`). Writes `downstream.txt`.
"""

from __future__ import annotations

from datetime import datetime

import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.experts.aging import common as K
from pcf.experts.aging import history as H
from pcf.experts.aging import ladder as L

c = pl.col


def prior() -> pl.DataFrame:
    import json

    inp = L.Inputs()
    verdicts = json.loads((K.report_dir() / "verdicts.json").read_text(encoding="utf-8"))
    ns, sp = H.next_share(inp, verdicts, "no-log")
    t = ns.filter(c("quantity") == "touch_share_next_season")
    return t.select("gsis_id", "season", aging_share="mean", aging_play="p_nonzero")


def report() -> dict:
    out = K.Report("downstream")
    out("# Aging downstream: next season's touch share on the yardstick", "",
        f"Started {datetime.now():%Y-%m-%d %H:%M} local.", "",
        "| Board | Input | Weeks | Rows | Gain (share of squared error) | 90% interval | Range score change | Copies' best | Counts |",
        "|---|---|---|---|---|---|---|---|---|")  # fmt: skip
    pr = prior()
    res = {}
    for target in ("receiving", "rushing"):
        board = Y.load_board(target, "rest")
        rows = board.features.select(*board.keys, "season", "week")
        early = rows.filter(c("week") <= 4).select(*board.keys)
        for name, cols in (("share", ["aging_share"]), ("share + still playing", ["aging_share", "aging_play"])):
            frame = rows.join(pr.select("gsis_id", "season", *cols), on=["gsis_id", "season"], how="left")
            frame = frame.drop("season", "week")
            for wk, sel in (("1-4", early), ("all", None)):
                r = Y.score_input(board, frame, f"aging {name}", rows=sel, beside=("participation",),
                                  copies=K.COPIES)  # fmt: skip
                res[(target, name, wk)] = r
                out(f"| {target} | {name} | {wk} | {r['rows']:,} | {100 * r['alone']:+.2f}% | "
                    f"{100 * r['alone_lo']:+.2f}% to {100 * r['alone_hi']:+.2f}% | {100 * r['range_alone']:+.2f}% | "
                    f"{100 * r['copies_max']:+.2f}% | {r['counts']} |")  # fmt: skip
                out.metric(f"ds_{target}_{name.replace(' ', '_').replace('+', 'and')}_{wk}", r["alone"])
    cover = rows.join(pr, on=["gsis_id", "season"], how="left")["aging_share"].is_not_null().mean()
    out("", f"Board rows with an aging prior (rushing board): {cover:.1%} (rookies and players new to "
        "the skill positions have none; they get the median).",
        f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")  # fmt: skip
    out.save()
    return res
