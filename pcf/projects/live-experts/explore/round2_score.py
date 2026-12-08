"""live-experts round 2, "The replay" and "The scorecards": the new models' 2026 replay rows scored
as `pcf ledger score --record replay` scores them. A folder holding `replay/2026/<run>` may be named,
to score a replay that wasn't pushed.

Run from pcf/: PYTHONPATH=src .venv/Scripts/python.exe projects/live-experts/explore/round2_score.py [folder]
"""

# ruff: noqa: E501
from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

from pcf.core.seal import seal
from pcf.validation import ledger_score, live
from pcf.validation.adapters.truth import PIPELINES

c = pl.col
STEPS_2_3 = ("td-expert", "opportunity-quality", "availability", "player-opportunity", "qb-talent", "environment")
STEP_4 = ("vacated-live", "line-play", "dline-play", "game-replay")

if __name__ == "__main__":
    seal()
    clone = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    NEW = STEP_4 if clone else STEPS_2_3
    card = ledger_score.scorecard("replay", clone)
    close = ledger_score.close_card("replay", clone)
    new = card.filter(c("model").str.split("/").list.first().is_in(list(NEW)))
    with pl.Config(tbl_rows=80, tbl_cols=12, tbl_width_chars=220, float_precision=3, fmt_str_lengths=50):
        print(new.drop("flag"))
        print(close.filter(c("model") == "environment/total"))
    written = [f"{project}/{v}" for project, v in live.MODELS] + list(PIPELINES)
    written = [m for m in written if m.split("/")[0] in NEW]
    print("not scored:", sorted(set(written) - set(new["model"])))
