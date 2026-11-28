"""The wind bet as a 2026 paper bet (I211; the CEO, 2026-11-28: "Yes track the wind bet as a paper
bet for 2026"; decision 0057, calls 32-36). No money: a record in the prediction ledger.

The bet is the build's, unchanged (SPOT_CHECK.md): the under at the close when the linear tax's
lean beyond the close is 1.5 points or more. The lean needs no line, only the conditions, so a
forecast made before kickoff fixes the bet; it is graded after the game against the close, as
the backtest was.

- `frozen()`: the linear rung on the total beyond the close, fit on every season 1999-2024 (the
  2025 vault stays closed, and the model doesn't learn from 2026): the model the build validated.
- `leans(fit, rows)`: each game's lean, its 80% range and the bet, with two shadow rules recorded
  beside it (the close alone: 15+ mph forecast wind; 0.02+ inches an hour), never scored first.

The live runner (the forecast fetch and the ledger write) is `pcf.validation.paper`.
"""

from __future__ import annotations

import polars as pl

from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.experts.environment import steps as S

c = pl.col
MODEL = "environment"
VARIANT = "wind_bet"
VERSION = "wind_bet_v1"  # the build's linear rung, frozen at 1999-2024
EDGE = 1.5  # points under the close (the brief's threshold)
Z80 = 1.2815515655446004
# What each ledger row carries beside the standard output (the bet and what made it)
PUBLISHES = (
    "bet_under",
    "rule_wind15",
    "rule_rain",
    "wind",
    "cold",
    "precip",
    "dome",
    "wx_source",
    "lead_hours",
)


def frozen(v=None) -> L.Fit:
    """The linear rung on the total less the close, fit on every game 1999-2024 with a close."""
    x = S.totals_rows(D.games(v or D.view()))
    y = (x["total"] - x["close_total"]).to_numpy()
    return L.fit(x, y, D.GAME_X, "ols")


def leans(f: L.Fit, rows: pl.DataFrame) -> pl.DataFrame:
    """`rows`: one a game, with the conditions (`data.conditions`). Adds `mean` (the lean beyond
    the close, points), its 80% range, `bet_under` and the two shadow rules."""
    lean = L.predict(f, rows)
    sd = L.spread(f, rows)
    return rows.with_columns(
        mean=pl.Series(lean),
        q10=pl.Series(lean - Z80 * sd),
        q50=pl.Series(lean),
        q90=pl.Series(lean + Z80 * sd),
    ).with_columns(
        bet_under=c("mean") <= -EDGE,
        rule_wind15=~c("dome") & (c("wind") >= 15),
        rule_rain=~c("dome") & (c("precip") >= 0.02),
    )
