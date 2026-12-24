"""The new history beside version 2 (the pinned one): what moved, and that its targets and carries
are the forecast the ship test scored.

    PYTHONPATH=src uv run python projects/player-opportunity/build3/history_check.py <run_id>
"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

from pcf.composites.player_opportunity import build as B  # noqa: E402
from pcf.composites.player_opportunity import frame as F  # noqa: E402
from pcf.config import get_config  # noqa: E402

c = pl.col
V2 = "ab0970f2822c431e97cb3f9c1482a6fb"


def main() -> None:
    R = C.Report("history_check")
    out = get_config().zone("outputs") / "player-opportunity"
    new = pl.read_parquet(out / sys.argv[1] / "history.parquet")
    old = pl.read_parquet(out / V2 / "history.parquet")
    R(f"version 3 ({sys.argv[1]}) {new.height:,} rows; version 2 {old.height:,}.")
    keys = [*B.KEYS, "quantity"]
    j = new.join(old.select(*keys, "mean"), on=keys, how="left", suffix="_v2")
    for row in (
        j.group_by("quantity")
        .agg(
            rows=pl.len(),
            new=c("mean_v2").is_null().sum(),
            moved=((c("mean") - c("mean_v2")).abs() > 1e-9).sum(),
        )
        .sort("quantity")
        .iter_rows(named=True)
    ):
        R(
            f"  {row['quantity']:24s} {row['rows']:>7,} rows, {row['moved']:>7,} moved, {row['new']:>7,} new"
        )
    for t in C.TARGETS:
        a = new.filter(c("quantity") == f"{t}_rung2").select(*B.KEYS, a="mean")
        b = old.filter(c("quantity") == t).select(*B.KEYS, b="mean")
        x = a.join(b, on=B.KEYS)
        R(
            f"  {t}_rung2 against version 2's {t}: largest difference {(x['a'] - x['b']).abs().max():.1e}"
        )
        s = pl.read_parquet(F.cache_dir() / "round3_final.parquet").select(*B.KEYS, s=f"{t}_pred")
        x = new.filter(c("quantity") == f"{t}_if_plays").join(s, on=B.KEYS)
        R(
            f"  {t}_if_plays against the scored forecast: {x.height:,} rows, largest difference {(x['mean'] - x['s']).abs().max():.1e}"
        )
    R.save()


if __name__ == "__main__":
    main()
