"""Where the funnel's files live. Import this first: it caps the threads (so eight sessions can
score together) and points `pcf` at the data folder, both of which must happen before polars,
numpy or pcf are imported."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

THREADS = "2"
for _v in ("POLARS_MAX_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = THREADS

FUNNEL = Path(__file__).resolve().parent
PCF = FUNNEL.parents[2]
SRC = PCF / "src"
# this checkout's package, ahead of whatever the environment has installed
sys.path.insert(0, str(SRC))


def data_dir() -> Path:
    """PCF_DATA_DIR, else this checkout's pcf/data, else the main checkout's (a git worktree has
    no data folder of its own). Every session must land on the same one: the log is shared."""
    if os.environ.get("PCF_DATA_DIR"):
        return Path(os.environ["PCF_DATA_DIR"])
    if (PCF / "data" / "interim").is_dir():
        return PCF / "data"
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=PCF, capture_output=True, text=True, check=True,
    ).stdout.strip()  # fmt: skip
    return Path(common).parent / "pcf" / "data"


DATA = data_dir()
os.environ["PCF_DATA_DIR"] = str(DATA)
HOME = Path(os.environ.get("FUNNEL_HOME") or DATA / "interim" / "funnel")

STAGES = {"haiku": (2020, [2019, 2020]), "sonnet": (2022, [2021, 2022]), "final": (2024, [2023, 2024])}
TRAIN_FROM = 2016  # the shipped forecast's calibration trains from here; tries are called from here
