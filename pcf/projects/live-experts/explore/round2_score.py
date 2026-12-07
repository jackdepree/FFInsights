"""live-experts round 2, "The replay" and "The scorecards": the new models' 2026 replay rows scored
as `pcf ledger score --record replay` scores them.

Run from pcf/: PYTHONPATH=src .venv/Scripts/python.exe projects/live-experts/explore/round2_score.py
"""

# ruff: noqa: E501
from __future__ import annotations

import polars as pl

from pcf.core.seal import seal
from pcf.validation import ledger_score, live

c = pl.col
NEW = ("td-expert", "opportunity-quality", "availability", "player-opportunity", "qb-talent", "environment")

if __name__ == "__main__":
    seal()
    card = ledger_score.scorecard("replay")
    close = ledger_score.close_card("replay")
    new = card.filter(c("model").str.split("/").list.first().is_in(list(NEW)))
    with pl.Config(tbl_rows=80, tbl_cols=12, tbl_width_chars=220, float_precision=3, fmt_str_lengths=50):
        print(new.drop("flag"))
        print(close.filter(c("model") == "environment/total"))
    written = [m for project, v in live.MODELS for m in [f"{project}/{v}"] if project in NEW]
    print("not scored:", sorted(set(written) - set(new["model"])))
