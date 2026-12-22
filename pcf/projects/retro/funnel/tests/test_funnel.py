"""The look-ahead check, the file rules and the shared log, on a small made-up league (no real
data, so these run anywhere): `python -m pytest projects/retro/funnel/tests`."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import polars as pl
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import paths  # noqa: E402, I001
import core  # noqa: E402

c = pl.col


@pytest.fixture(scope="module")
def data(tmp_path_factory) -> dict:
    """Six seasons of 8 weeks, 60 players, laid out like the frozen files."""
    rng = np.random.default_rng(0)
    rows, outcomes, folds = [], [], []
    gw = 0
    for season in range(2015, 2021):
        for week in range(1, 9):
            for p in range(60):
                pos = ("RB", "WR", "TE")[p % 3]
                level = 2 + p % 7
                keys = {"gsis_id": f"p{p:02d}", "game_id": f"{season}_{week:02d}"}
                rows.append({**keys, "season": season, "week": week, "gw": gw, "pos": pos})
                outcomes.append({**keys, "played": True, "targets": int(rng.poisson(level)),
                                 "carries": int(rng.poisson(1 + p % 3))})  # fmt: skip
                for fold in (2019, 2020):
                    if 2016 <= season <= fold:
                        folds.append({**keys, "raw_targets": float(level), "raw_carries": float(1 + p % 3),
                                      "nohist": 0.0, "fold": fold})  # fmt: skip
            gw += 1
    d = tmp_path_factory.mktemp("stage")
    frames = {"rows": pl.DataFrame(rows), "outcomes": pl.DataFrame(outcomes), "folds": pl.DataFrame(folds)}
    for name, f in frames.items():
        f.write_parquet(d / f"{name}.parquet")
    return {"dir": d, "scored": [2019, 2020], **frames}


def honest(tmp_path) -> Path:
    f = tmp_path / "honest.py"
    f.write_text(
        '"""His average so far."""\nimport polars as pl\n\n\ndef forecast(past, now):\n'
        '    m = past.group_by("gsis_id").agg(t_avg=pl.col("targets").mean())\n'
        '    return now.join(m, on="gsis_id", how="left").select("gsis_id", "game_id", "t_avg")\n'
    )
    return f


def test_an_honest_try_passes_and_never_sees_its_own_week(data, tmp_path):
    out = core.run_try(honest(tmp_path), data, seed=1)
    assert out.height == data["rows"].filter(c("season") >= paths.TRAIN_FROM).height
    res = core.score(data, out, copies=3)
    assert res["n"] == 2 * 8 * 60


@pytest.mark.parametrize("cheat", ["own_week.py", "next_week.py"])
def test_the_look_ahead_check_catches(cheat, data):
    with pytest.raises(core.LookAhead):
        core.run_try(HERE / "cheats" / cheat, data, seed=1)


@pytest.mark.parametrize("cheat", ["own_week.py", "next_week.py"])
def test_the_file_rules_refuse_the_cheats_first(cheat):
    with pytest.raises(core.Rejected):
        core.check_file(HERE / "cheats" / cheat)


def test_a_random_try_is_caught_as_not_repeatable(data, tmp_path):
    f = tmp_path / "unseeded.py"
    f.write_text(
        '"""Noise."""\nimport numpy as np\nimport polars as pl\n\n\ndef forecast(past, now):\n'
        '    return now.select("gsis_id", "game_id", t_n=pl.Series(np.random.random(now.height)))\n'
    )
    with pytest.raises(core.LookAhead):
        core.run_try(f, data, seed=1)


@pytest.mark.parametrize(
    "line",
    [
        "import os", "import pcf", "from polars import read_parquet", "x = pl.read_csv('a')",
        "x = open('a')", "x = pl.DataFrame.deserialize('a')", "import scipy.io",
        "x = getattr(pl, 'read_' + 'parquet')", "x = pl.__dict__", "from sklearn import datasets",
    ],
)  # fmt: skip
def test_file_rules(line, tmp_path):
    f = tmp_path / "t.py"
    f.write_text(f'"""Idea."""\nimport polars as pl\n{line}\n\n\ndef forecast(past, now):\n    return now\n')
    with pytest.raises(core.Rejected):
        core.check_file(f)


WRITER = """
import sys
sys.path.insert(0, sys.argv[1])
import paths, core
for i in range(150):
    core.append({"who": sys.argv[2], "i": i, "pad": "x" * 6000})
"""


def test_the_log_survives_eight_writers_at_once(tmp_path, monkeypatch):
    log = tmp_path / "log.jsonl"
    monkeypatch.setenv("FUNNEL_LOG", str(log))
    script = tmp_path / "writer.py"
    script.write_text(WRITER)
    ps = [subprocess.Popen([sys.executable, str(script), str(HERE.parent), str(k)]) for k in range(8)]
    assert all(p.wait() == 0 for p in ps)
    got = [json.loads(x) for x in log.read_text().splitlines()]
    assert sorted((r["who"], r["i"]) for r in got) == sorted((str(k), i) for k in range(8) for i in range(150))


def test_the_final_read_runs_once(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "HOME", tmp_path)
    monkeypatch.setenv("FUNNEL_LOG", str(tmp_path / "log.jsonl"))
    core.claim_final("a", hashlib.sha256(b"1").hexdigest())
    for name, content in (("a", b"2"), ("b", b"1")):  # edited, or renamed
        with pytest.raises(core.Rejected):
            core.claim_final(name, hashlib.sha256(content).hexdigest())
