"""A stand-in for `pcf.validation.job` in the runner's tests: it leaves toy rows, unless told to
crash or hang. A job named `*/empty` finishes with nothing."""

import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import polars as pl

from pcf.validation import live

spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
planted = spec["plant"].get(spec["name"])
if planted == "crash":
    raise RuntimeError("planted crash")
if planted == "hang":
    time.sleep(600)
if spec["name"].endswith("/empty"):
    sys.exit(0)
now = datetime.fromisoformat(spec["now"])
utc = pl.Datetime("us", "UTC")
rows = pl.DataFrame(
    {
        "game_id": ["2023_03_A_B", "2023_03_C_D"],
        "as_of": [now - timedelta(hours=1)] * 2,
        "quantity": ["points"] * 2,
        "mean": [1.0, 2.0],
        "q10": [0.0, 1.0],
        "q50": [1.0, 2.0],
        "q90": [2.0, 3.0],
        "model": [spec["name"]] * 2,
        "model_version": ["live"] * 2,
        "run_id": [spec["run_id"]] * 2,
        "train_end": [now - timedelta(days=2)] * 2,
        "cadence": ["in_season"] * 2,
        # one game has kicked off by `now`: the run must leave it out
        "kickoff": [now - timedelta(minutes=5), now + timedelta(days=1)],
    },
    schema_overrides={"as_of": utc, "train_end": utc, "kickoff": utc},
)
live.save_output(Path(spec["out"]), live.Output(spec["name"], rows, ["game_id"]))
