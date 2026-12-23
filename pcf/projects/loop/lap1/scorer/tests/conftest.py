"""A toy stage on made-up data, in a temp folder: the real files are never touched."""

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import polars as pl
import pytest

HERE = Path(__file__).resolve().parents[1]
_TMP = tempfile.mkdtemp(prefix="loop1_test_")
os.environ["LOOP_HOME"] = _TMP
os.environ["LOOP_LOG"] = str(Path(_TMP) / "tries.jsonl")
os.environ["LOOP_DATA_DIR"] = _TMP
sys.path.insert(0, str(HERE))

STATS = ["passing_yards", "rushing_yards", "receiving_yards", "receptions"]


def make_stage(stage: str = "search", weeks: int = 14, per_week: int = 120, effect: float = 0.12, seed: int = 0) -> Path:
    import paths

    rng = np.random.default_rng(seed)
    rows = []
    for w in range(1, weeks + 1):
        for i in range(per_week):
            rows.append((f"P{w}_{i}", f"2024_{w:02d}_G{i % 12}", "xyz"[i % 3], STATS[i % 4], 202400 + w))
    d = pl.DataFrame(rows, schema=["gsis_id", "game_id", "pos", "stat", "gw"], orient="row")
    n = d.height
    x = rng.standard_normal(n)
    close = rng.integers(2, 90, n) + 0.5
    over = (rng.random(n) < 0.47 + effect * np.tanh(x) / 2).astype(int)
    lines = d.with_columns(close=pl.Series(close), open=pl.Series(close + rng.integers(-2, 3, n)), x=pl.Series(x))
    oc = d.select("gsis_id", "game_id", "stat", "gw").with_columns(void=pl.lit(False), push=pl.lit(False), over=pl.Series(over).cast(pl.Int8))
    hist = d.select("gsis_id", "game_id", "gw", ytoy=pl.Series(over))
    out = Path(_TMP) / stage
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, df in (("lines", lines), ("history", hist), ("outcomes", oc)):
        df.write_parquet(out / f"{name}.parquet")
        files[f"{name}.parquet"] = hashlib.sha256((out / f"{name}.parquet").read_bytes()).hexdigest()
    sc = paths.STAGES[stage]["scored"]
    (out / "manifest.json").write_text(json.dumps({"stage": stage, "last_gw": paths.STAGES[stage]["last"], "scored": list(sc), "files": files}), encoding="utf-8")
    return out


@pytest.fixture(scope="session")
def stage_dir():
    return make_stage()


@pytest.fixture()
def tryfile(tmp_path):
    def write(src: str, name: str = "t.py") -> Path:
        p = tmp_path / name
        p.write_text(src, encoding="utf-8")
        return p

    return write
