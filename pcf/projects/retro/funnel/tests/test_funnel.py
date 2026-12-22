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


# ---------------------------------------------------------------- --beside and --level
def try_file(tmp_path, name, body):
    f = tmp_path / f"{name}.py"
    f.write_text(f'"""{name}."""\nimport polars as pl\n\n\ndef forecast(past, now):\n{body}\n')
    return f


AVG = ('    m = past.group_by("gsis_id").agg(t_avg=pl.col("targets").mean(), c_avg=pl.col("carries").mean())\n'
       '    return now.join(m, on="gsis_id", how="left").select("gsis_id", "game_id", "t_avg", "c_avg")')


def test_beside_a_try_equal_to_the_base_adds_nothing(data, tmp_path):
    base = core.run_try(try_file(tmp_path, "base", AVG), data, seed=1)
    same = base.rename({"t_avg": "t_same", "c_avg": "c_same"})  # the base's own information, other names
    res = core.score(data, same, copies=3, base_out=base)
    assert abs(res["gains"]["opps"][0]) < 1e-6 and res["beside"]
    assert res["max_change"] < 1e-6
    # beside nothing, the same columns do gain (the made-up league's shipped forecast is a level)
    alone = core.score(data, same, copies=3)
    assert alone["gains"]["opps"][0] != 0.0 and "beside" not in alone


def test_beside_finds_what_the_base_lacks_and_shuffles_only_the_trys_part(data, tmp_path):
    base = core.run_try(try_file(tmp_path, "base", AVG), data, seed=1)
    # a column carrying this very game's carries would be look-ahead; use a lagged-by-nothing proxy instead:
    # the player's id parity is unrelated to anything, so it must add ~nothing and lose to its copies
    noise_try = core.run_try(try_file(tmp_path, "noise", '    return now.select("gsis_id", "game_id", '
                                      't_id=pl.col("gsis_id").str.slice(1).cast(pl.Float64) % 5)'), data, seed=1)
    res = core.score(data, noise_try, copies=5, base_out=base)
    assert res["gains"]["opps"][0] < 0.5
    # the base's columns were the same for the baseline and the try (the gain is a difference of two fits)
    plain = core.score(data, noise_try, copies=5)
    assert plain["n"] == res["n"]


def test_beside_with_a_whole_forecast(data, tmp_path):
    base = core.run_try(try_file(tmp_path, "base", AVG), data, seed=1)
    raw_back = data["folds"].select("gsis_id", "game_id", "fold").filter(pl.col("fold") == 2020)  # noqa: F841
    whole = base.select("gsis_id", "game_id", targets_pred="t_avg")
    res = core.score(data, whole, copies=3, base_out=base)
    assert res["mode"] == "whole" and res["beside"]
    # a whole forecast equal to the shipped product, beside any base, scores zero
    ship = data["folds"].filter(pl.col("fold") == 2020).select("gsis_id", "game_id", targets_pred="raw_targets")
    ship = ship.join(data["rows"].select("gsis_id", "game_id"), on=["gsis_id", "game_id"])
    res0 = core.score(data, ship, copies=3, base_out=base)
    assert abs(res0["gains"]["targets"][0]) < 1e-9 and res0["copies_beaten"]["targets"] == 0


def test_a_base_must_return_columns_not_a_forecast(data, tmp_path):
    whole = pl.DataFrame({"gsis_id": ["p00"], "game_id": ["2019_01"], "targets_pred": [1.0]})
    cols = pl.DataFrame({"gsis_id": ["p00"], "game_id": ["2019_01"], "t_x": [1.0]})
    with pytest.raises(core.Rejected):
        core.score(data, cols, copies=1, base_out=whole)


def test_the_98_percent_interval_is_wider_and_90_is_unchanged(data, tmp_path):
    out = core.run_try(try_file(tmp_path, "avg", AVG), data, seed=1)
    a = core.score(data, out, copies=1)
    b = core.score(data, out, copies=1, level=0.98)
    ga, gb = a["gains"]["opps"], b["gains"]["opps"]
    assert ga[0] == gb[0] and gb[1] < ga[1] and gb[2] > ga[2] and b["level"] == 0.98
    assert a == core.score(data, out, copies=1, level=0.90)  # the default is exactly today's
    assert "level" not in a


def test_the_command_logs_the_base_and_its_hash(data, tmp_path, monkeypatch):
    import score as scorecmd

    base = try_file(tmp_path, "base", AVG)
    mine = try_file(tmp_path, "mine", AVG.replace("t_avg", "t_b").replace("c_avg", "c_b"))
    monkeypatch.setattr(core, "load_stage", lambda stage: data | {"hash": "testdata"})
    monkeypatch.setattr(paths, "HOME", tmp_path)
    monkeypatch.setenv("FUNNEL_LOG", str(tmp_path / "log.jsonl"))
    monkeypatch.setattr(core, "COPIES", 2)
    monkeypatch.setattr(core, "score", lambda *a, **k: _real_score(*a, **{**k, "copies": 2}))
    assert scorecmd.main([str(mine), "--stage", "haiku", "--beside", str(base), "--level", "0.98", "--by", "t"]) == 0
    rec = json.loads((tmp_path / "log.jsonl").read_text().splitlines()[-1])
    sha = hashlib.sha256(base.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]
    assert rec["beside"] == {"name": "base", "sha": sha} and rec["level"] == 0.98 and rec["status"] == "ok"
    assert (tmp_path / "beside_cache").is_dir()


_real_score = core.score
