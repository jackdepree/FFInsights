"""The brief's yardstick read of the I892 forecast (a report only, never a gate): the opposing
defense's blitz card (keyed to its coordinator) as an input to the crude forecast of a team's
yards next game. Run from pcf/ after the score stage:

    python projects/play-caller/yardstick_read.py <build folder>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.experts.coaching_choices import data as CD
from pcf.experts.play_caller import blitz as B
from pcf.experts.play_caller import ladder as L
from pcf.experts.play_caller.run import load

c = pl.col
out = Path(sys.argv[1])
rows = B.table_rows(load(out)["tables"]["def"])
cards = []
for s in range(2018, 2025):
    a, b = rows["season"] < s, rows["season"] == s
    if a.sum() < B.TRAIN_MIN:
        continue
    X = np.column_stack([rows["own"][a], rows["dc"][a]])
    w = L.solve(X, rows["z"][a], np.zeros(2), np.full(2, L.W_MAX))
    pred = np.column_stack([rows["own"][b], rows["dc"][b]]) @ w
    cards.append(pl.DataFrame({"season": s, "opp": rows["team"][b], "opp_dc_blitz": pred}))
cards = pl.concat(cards)

board = Y.load_board("team", "next")
parts = c("game_id").str.split("_")
frame = (
    board.features.select("game_id", "team", "season")
    # game ids keep a franchise's old code (OAK), the team column doesn't
    .with_columns(
        away=parts.list.get(2).replace(CD.FRANCHISE), home=parts.list.get(3).replace(CD.FRANCHISE)
    )
    .with_columns(opp=pl.when(c("team") == c("home")).then("away").otherwise("home"))
    .join(cards, on=["season", "opp"], how="left")
    .select(*board.keys, "opp_dc_blitz")
)
read = Y.score_input(board, frame, "opp_dc_blitz", copies=19)
print(json.dumps(read, indent=1, default=str))
(out / "yardstick.json").write_text(json.dumps(read, indent=1, default=str), encoding="utf-8")
