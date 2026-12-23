"""Where the lap-1 scorer's files live. Import this first: it caps the threads (so several sessions
can score together) before polars or numpy are imported."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

for _v in ("POLARS_MAX_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "2")

HERE = Path(__file__).resolve().parent
PCF = HERE.parents[3]
VAULT_FIRST = 2026  # the props vault: nothing from this season is ever read here
LAST_SEASON = 2025


def data_dir() -> Path:
    """LOOP_DATA_DIR, else PCF_DATA_DIR, else this checkout's pcf/data, else the main checkout's
    (a git worktree has no data folder of its own). The scorer only reads it, and writes only
    in interim/loop_lap1/."""
    for k in ("LOOP_DATA_DIR", "PCF_DATA_DIR"):
        if os.environ.get(k):
            return Path(os.environ[k])
    if (PCF / "data" / "interim").is_dir():
        return PCF / "data"
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=PCF, capture_output=True, text=True, check=True,
    ).stdout.strip()  # fmt: skip
    return Path(common).parent / "pcf" / "data"


DATA = data_dir()
HOME = Path(os.environ.get("LOOP_HOME") or DATA / "interim" / "loop_lap1")

# stage -> (last game-week kept (season*100+week), scored game-weeks (first, last), folder)
STAGES = {
    "search": {"last": 202418, "scored": (202401, 202418)},
    "gate": {"last": 202513, "scored": (202501, 202513)},
}
STAT_ORDER = ["passing_yards", "rushing_yards", "receiving_yards", "receptions"]
