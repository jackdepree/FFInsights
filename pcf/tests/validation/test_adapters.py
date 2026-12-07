"""The adapter plumbing (live-experts round 2): a job that needs another waits for it and gets its
rows, a missing input fails loudly, pipeline rows come out in the standard schema, and the ledger
keeps a count's spread."""

import json
from datetime import UTC, datetime, timedelta

import polars as pl
import pytest

from pcf.core import jobs, ledger
from pcf.core.contract import COUNT_PARTS, OUTPUT_SCHEMA
from pcf.validation import live
from pcf.validation.adapters import common as A

c = pl.col
NOW = datetime(2026, 12, 12, 17, tzinfo=UTC)


def rows(**extra) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "game_id": ["2026_14_A_B"],
            "as_of": [NOW],
            "quantity": ["total"],
            "mean": [1.0],
            "q10": [0.0],
            "q50": [1.0],
            "q90": [2.0],
            "train_end": [NOW - timedelta(days=200)],
            "kickoff": [NOW + timedelta(days=1)],
            **extra,
        }
    )


def test_a_pipeline_output_is_the_standard_schema_plus_kickoff():
    out = A.output("x/total", rows(line=[44.5]), ["game_id"], "run", "v1", ("line",))
    assert out.rows.columns == ["game_id", *OUTPUT_SCHEMA, "kickoff", "line"]
    assert out.rows["model"][0] == "x/total" and out.publishes == ("line",)


def test_a_missing_input_fails_loudly():
    out = A.output("p/a", rows(), ["game_id"], "run", "v1")
    assert A.needed({"p/a": [out]}, "p/a").height == 1
    with pytest.raises(RuntimeError, match="needs p/a"):
        A.needed({"p/a": []}, "p/a")


def test_a_job_waits_for_what_it_needs_and_is_told_where(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(live, "NEEDS", {"toy/b": ("toy/a",)})
    monkeypatch.setattr(jobs, "run", lambda todo, *a, **k: seen.extend(todo))
    live.run_jobs({"toy/b": [], "toy/a": ["toy/a"]}, tmp_path, {}, save=None)
    assert [j.after for j in seen] == [("toy/a",), ()]
    spec = json.loads((tmp_path / "toy__b" / "spec.json").read_text(encoding="utf-8"))
    assert spec["needs"] == {"toy/a": str(tmp_path / "toy__a")}


def test_the_plan_makes_every_model_once_and_every_adapter_finds_its_inputs():
    plan = live.job_plan()
    made = [m for models in plan.values() for m in models]
    assert sorted(made) == sorted(f"{p}/{v}" for p, v in live.MODELS)
    assert len(plan["td-expert"]) > 1 and plan["elo/margin"] == ["elo/margin"]
    for name, needs in live.NEEDS.items():
        assert name in live.ADAPTERS and all(live.job_of(m, plan) for m in needs)
    for module in live.ADAPTERS.values():
        m = __import__(module, fromlist=["forecast", "replay"])
        assert callable(m.forecast) and callable(m.replay)


def test_the_ledger_keeps_a_counts_spread(tmp_path):
    parts = {"alpha": [0.1], "power": [1.0], "p_one": [0.4], "p_two": [0.1]}
    assert list(parts) == list(COUNT_PARTS)
    out = A.output("x/total", rows(), ["game_id"], "run", "v1").rows
    out = out.with_columns(pl.lit(v[0]).alias(k) for k, v in parts.items())
    run = ledger.open_run(2026, "test", NOW, "abc", NOW, "live", tmp_path)
    run.write("x/total", out, ["game_id"], "count", now=NOW)
    [path] = run.folder.glob("*.parquet")
    assert pl.read_parquet(path).select(list(parts)).row(0) == (0.1, 1.0, 0.4, 0.1)
