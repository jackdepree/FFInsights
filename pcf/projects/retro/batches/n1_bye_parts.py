# ruff: noqa: E501
"""Night batch N1, I11's follow-up (after its result, so not a pre-registered test): where does
the off-bye miss under `trees_week` sit? In the chance of no snap, or in the share when he plays?
Re-walks `trees_week` as it is on `n1_walk.py`'s cached features (2016-2024 scored; 2025 never read).
Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n1_bye_parts.py > projects/retro/batches/n1_bye_parts.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
from n1_walk import BASE, CACHE, KEYS, TEST, interval, option  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import Gateway  # noqa: E402
from pcf.validation import backtest  # noqa: E402

c = pl.col


def main() -> None:
    feats, targets = backtest.load_features(CACHE)
    e = option(BASE)()
    gw = Gateway()
    first = max(get_config().seasons.first_train, e.first_train or 0)
    every = backtest.steps(gw.calendar, e.cadence, range(min(first, TEST[0]), TEST[-1] + 1), e.run, e.event)
    test = [s.index for s in every if s.season in TEST]
    pred = backtest.walk(e, feats, targets, every, test, "season", backtest.HALF_LIFE)
    h = pred.join(targets.select(*KEYS, "y"), on=KEYS, how="inner").join(
        feats.select(*KEYS, "off_bye", "position", "report", "missed_streak", "depth1"), on=KEYS
    ).with_columns(step=c("game_id").str.slice(0, 7))
    print("2016-2024, trees_week as it is. Points of share; 90% interval by weeks")
    for label, ex in (("off a bye", c("off_bye") == 1), ("not off a bye", c("off_bye") == 0)):
        sub = h.filter(ex)
        z = sub.with_columns(zero=(c("y") == 0).cast(pl.Float64), said=1 - c("p_nonzero"))
        m, lo, hi = interval(((z["zero"] - z["said"]) * 100).to_numpy(), z["step"].to_numpy())
        print(f"  {label:<14} no snap: was {100 * z['zero'].mean():.1f}%, said {100 * z['said'].mean():.1f}% (gap {m:+.2f}, {lo:+.2f} to {hi:+.2f}); {sub.height:,} rows")
        pl_ = sub.filter(c("y") > 0)
        m, lo, hi = interval(((pl_["y"] - pl_["if_nonzero_mean"]) * 100).to_numpy(), pl_["step"].to_numpy())
        print(f"  {label:<14} share when he plays: actual less forecast {m:+.2f} ({lo:+.2f} to {hi:+.2f}); {pl_.height:,} rows")
    print("\nOff a bye, by kind (whole forecast, actual less forecast)")
    b = h.filter(c("off_bye") == 1).with_columns(r=(c("y") - c("mean")) * 100)
    for label, ex in (("listed on the report", c("report") >= 1), ("not listed", c("report") == 0),
                      ("back from missed games", c("missed_streak") > 0), ("starters (depth 1)", c("depth1") == 1),
                      ("not starters", c("depth1") == 0)):  # fmt: skip
        sub = b.filter(ex)
        m, lo, hi = interval(sub["r"].to_numpy(), sub["step"].to_numpy())
        print(f"  {label:<24} {m:+.2f} ({lo:+.2f} to {hi:+.2f}); {sub.height:,} rows")


if __name__ == "__main__":
    main()
