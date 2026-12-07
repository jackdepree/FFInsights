"""The live run end to end on stand-in jobs (live-experts round 2, "Nothing missed silently"): a
crash and a hang are recorded, every other model is written, the heartbeat says so; nothing due and
a failed pull still leave a heartbeat; and the missed-run card counts the gaps."""

import json
import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import polars as pl
import pytest

from pcf.config import Seasons, get_config
from pcf.core import heartbeat, ledger
from pcf.validation import ledger_score, live

from . import world

c = pl.col
LIVE = 2023
FAKE = Path(__file__).with_name("fake_job.py")
MODELS = [("toy", "a"), ("toy", "b"), ("toy", "c"), ("toy", "d")]


@pytest.fixture
def trial_run(monkeypatch, tmp_path):
    """`live.run` over the synthetic league, with stand-in jobs, writing only under tmp_path."""
    cfg = replace(get_config(), seasons=Seasons(2020, 2021, 2022, LIVE), data_dir=tmp_path)
    for module in (live, ledger, heartbeat):
        monkeypatch.setattr(module, "get_config", lambda: cfg)
    monkeypatch.setattr(live, "Gateway", world.gateway)
    monkeypatch.setattr(live, "JOB", (sys.executable, str(FAKE)))
    monkeypatch.setattr(ledger, "code_state", lambda: {"commit": "abc", "branch": "x", "dirty": []})
    from pcf.data.timeline.moments import game_moments

    week3 = game_moments(world.gateway().calendar, "tuesday").filter(
        (c("season") == LIVE) & (c("week") == 3)
    )
    return week3["moment"].min() + timedelta(hours=1)


def beats(cfg_root: Path):
    return heartbeat.read(LIVE, clone=cfg_root / "ledger" / "trial")


def test_a_planted_crash_and_hang_cost_only_themselves(trial_run, tmp_path):
    with pytest.raises(RuntimeError, match="models failed"):
        live.run(
            now=trial_run,
            models=MODELS,
            refresh=False,
            send=False,
            plant={"toy/b": "crash", "toy/c": "hang"},
            limits={"toy/c": 3.0},
        )
    [folder] = (tmp_path / "ledger" / "trial" / "ledger" / str(LIVE)).iterdir()
    record = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    assert sorted(record["models"]) == ["toy/a", "toy/d"]
    assert record["failed"]["toy/b"].startswith("crashed")
    assert record["failed"]["toy/c"].startswith("overrun")
    assert all(
        m["left_out_after_kickoff"] == 1 and m["rows"] == 1 for m in record["models"].values()
    )
    [beat] = beats(tmp_path)
    assert beat["finished"] and sorted(beat["written"]) == ["toy/a", "toy/d"]
    assert sorted(beat["failed"]) == ["toy/b", "toy/c"]


def test_a_run_that_counts_refuses_planted_failures(trial_run):
    with pytest.raises(ledger.LedgerRefused):
        live.run(plant={"toy/a": "crash"}, send=True)


def test_nothing_due_still_leaves_a_heartbeat(trial_run, tmp_path):
    quiet = datetime(2023, 3, 1, tzinfo=UTC)
    assert live.run(now=quiet, models=MODELS, refresh=False, send=False) is None
    [beat] = beats(tmp_path)
    assert beat["finished"] and beat["nothing_due"] and beat["written"] == []


def test_a_run_that_fails_outright_says_why(trial_run, tmp_path, monkeypatch):
    def broken():
        raise ImportError("a blocked library")

    monkeypatch.setattr(live, "Gateway", broken)
    with pytest.raises(ImportError):
        live.run(now=trial_run, models=MODELS, refresh=False, send=False)
    [beat] = beats(tmp_path)
    assert "blocked library" in beat["error"]


def test_a_failed_pull_runs_on_the_data_here(trial_run, tmp_path, monkeypatch):
    def down(season):
        raise RuntimeError("nflverse is down")

    monkeypatch.setattr(live, "pull", down)
    monkeypatch.setattr(live, "last_fetch", lambda: trial_run - timedelta(days=1))
    out = live.run(now=trial_run, models=MODELS[:1], send=False)
    record = json.loads((out.folder / "run.json").read_text(encoding="utf-8"))
    assert "nflverse is down" in record["data"]["pull_error"]
    assert list(record["models"]) == ["toy/a"]


def test_a_model_with_no_rows_is_recorded_not_failed(trial_run, tmp_path):
    out = live.run(
        now=trial_run, models=[("toy", "a"), ("toy", "empty")], refresh=False, send=False
    )
    record = json.loads((out.folder / "run.json").read_text(encoding="utf-8"))
    assert record["no_rows"] == ["toy/empty"] and record["failed"] == {}
    [beat] = beats(tmp_path)
    assert beat["no_rows"] == ["toy/empty"]


def test_time_limits_are_three_times_the_trial_and_at_least_five_minutes():
    assert live.limit_seconds("schemes-v2/tempo_season") == 300
    assert live.limit_seconds("participation/trees_week") == 3 * 660
    assert live.limit_seconds("something/new") == 300


def test_missed_and_dead_runs_are_counted(tmp_path):
    """Saturday 12:00 ran, Tuesday 10:00 is missing, Thursday's died, Saturday's lost a model."""

    def at(day, hour=17, minute=0):
        return datetime(2026, 12, day, hour, minute, tzinfo=UTC)

    def beat(started, **end):
        b = heartbeat.start(2026, "x", started, clone=tmp_path, push=False)
        if end:
            b.end(**end)

    beat(at(5), written=["a", "b"], failed={})
    beat(at(10))  # Thursday: started, never finished
    beat(at(12, 18, 30), written=["a"], failed={"b": "overrun"})
    card = ledger_score.runs_card(tmp_path, now=at(13))
    assert card["status"].to_list() == [
        "ran",
        "missed",
        "died (started, never finished)",
        "models failed",
    ]
    assert card["written"].to_list() == [2, 0, 0, 1]
    assert card["late_minutes"].to_list()[-1] == 90
