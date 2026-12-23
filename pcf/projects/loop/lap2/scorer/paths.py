"""Where the scorer's files live, and the seasons each stage may hold. Import this first: it caps
the threads before polars or numpy are imported and puts this checkout's `src` on the path."""

from __future__ import annotations

import os
import subprocess
import sys
import warnings
from pathlib import Path

for _v in ("POLARS_MAX_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "2")

HERE = Path(__file__).resolve().parent
PCF = HERE.parents[3]
sys.path.insert(0, str(PCF / "src"))


def data_dir() -> Path:
    """PCF_DATA_DIR, else this checkout's pcf/data, else the main checkout's (a git worktree has
    no data folder of its own). Read only, except interim/loop_lap2/."""
    if os.environ.get("PCF_DATA_DIR"):
        return Path(os.environ["PCF_DATA_DIR"])
    if (PCF / "data" / "tables").is_dir():
        return PCF / "data"
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=PCF, capture_output=True, text=True, check=True,
    ).stdout.strip()  # fmt: skip
    return Path(common).parent / "pcf" / "data"


DATA = data_dir()
os.environ["PCF_DATA_DIR"] = str(DATA)  # pcf.config reads it
HOME = Path(os.environ.get("LAP2_HOME") or DATA / "interim" / "loop_lap2")

try:  # the lasso's small-penalty convergence warnings say nothing here
    from sklearn.exceptions import ConvergenceWarning

    warnings.filterwarnings("ignore", category=ConvergenceWarning)
except ImportError:
    pass

FIRST_DATA = 2013  # snap counts start here
FIRST_TRAIN = 2016  # the opponent's experts start here
BLOCKED = 2025  # no stage file holds this season or later; only the line check reads 2025 wk 1-13
LINE_SEASON, LINE_LAST_WEEK = 2025, 13

# stage -> the last season in its files, and the seasons scored
STAGES = {
    "search": {"last": 2022, "scored": (2019, 2020, 2021, 2022)},
    "gate": {"last": 2024, "scored": (2023, 2024)},
}
