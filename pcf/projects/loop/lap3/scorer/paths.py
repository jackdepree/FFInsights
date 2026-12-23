"""Where the scorer's files live and which seasons each stage may hold. Import this first: it caps
the threads, seals the vault and puts this checkout's `src` on the path."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

for _v in ("POLARS_MAX_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "4")

HERE = Path(__file__).resolve().parent
PCF = HERE.parents[3]
sys.path.insert(0, str(PCF / "src"))


def data_dir() -> Path:
    """PCF_DATA_DIR, else this checkout's pcf/data, else the main checkout's (a git worktree has
    no data folder of its own). Read only, except interim/loop_lap3/."""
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

from pcf.core.seal import seal  # noqa: E402

seal()  # any read reaching 2025 raises

HOME = Path(os.environ.get("LAP3_HOME") or DATA / "interim" / "loop_lap3")
BUILD = HOME / "v1"  # the frozen files; a change to build.py means a new folder, never an overwrite
OLD_BUILD = HOME / "old_v1"  # the old era's (old_build.py)

FIRST, LAST = 2016, 2024
# stage -> the last credit season a try is handed, and the seasons scored (credit of s scores s+1)
STAGES = {
    "search": {"credit_last": 2021, "scored": (2019, 2020, 2021, 2022)},
    "gate": {"credit_last": 2023, "scored": (2023, 2024)},
}
