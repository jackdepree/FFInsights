# ruff: noqa: E501
"""One full WAR build with a chosen VOE job_values version, saved beside, never over, the published
one (projects/war/QB_SEAT_RULES.md). Nothing is logged to MLflow and no pin moves.

    python -u projects/war/qb_seat/build.py <voe_version>   # 1 = today's WAR (the control)
"""

import sys
import uuid
from pathlib import Path

from pcf.config import get_config
from pcf.core.seal import seal
# A record: it rebuilt versions 1 and 3 of the voe pin at c93c8d60 to a25b12cb. Since war version 5 the
# run adds the quarterback's seat itself, so it no longer rebuilds "today's WAR" without it.
from pcf.experts.war import data as D
from pcf.experts.war import run as W

version = int(sys.argv[1])
D.INPUTS["voe/job_values"] = version
run_id = uuid.uuid4().hex
folder = get_config().zone("outputs") / "war" / run_id
W.FOLDER = folder / "text"  # the report and board CSVs; projects/war/build is left alone
keep, ranges = {}, W.ranges


def keep_units(df, cols):
    keep["units"] = df
    return ranges(df, cols)


def finish(out, log, fc, ratings, board, spec, feats, mults):
    """run.finish without MLflow, plus the full unit-game table the forecast was fit on."""
    W.FOLDER.mkdir(parents=True, exist_ok=True)
    keep["units"].write_parquet(folder / "units_full.parquet")
    fc.write_parquet(folder / "forecast.parquet")
    ratings.write_parquet(folder / "ratings.parquet")
    board.write_parquet(folder / "board.parquet")
    mults.write_parquet(folder / "multipliers.parquet")
    out(f"shipped columns: {feats}; voe/job_values {version}; run {run_id}")
    (folder / "report.txt").write_text("\n".join(out.lines) + "\n", encoding="utf-8")


W.ranges, W.finish = keep_units, finish
seal()
W.main(log=False)
print("FOLDER", folder)
