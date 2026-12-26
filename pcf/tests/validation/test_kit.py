"""The autopilot's test kit on made-up data: what it refuses, when it stops, and what it logs."""

import json
from datetime import UTC, datetime, timedelta

import numpy as np
import polars as pl
import pytest
import yaml

from pcf.validation import kit

SEASONS, WEEKS, TEAMS = range(2019, 2023), range(1, 13), 30
TABLE = "outputs/t/0123456789abcdef/table.parquet"
SOURCE = "outputs/s/fedcba9876543210/history.parquet"


@pytest.fixture
def world(tmp_path):
    """A target driven by `base` and, for real, by the source's `x`; `junk` is noise."""
    rng = np.random.default_rng(3)
    rows = [(s, w, t) for s in SEASONS for w in WEEKS for t in range(TEAMS)]
    n = len(rows)
    kickoff = [datetime(s, 9, 1, 17, tzinfo=UTC) + timedelta(weeks=w - 1) for s, w, _ in rows]
    base, x = rng.standard_normal(n), rng.standard_normal(n)
    y = base + 0.4 * x + rng.standard_normal(n)
    table = pl.DataFrame(
        {
            "season": [r[0] for r in rows],
            "week": [r[1] for r in rows],
            "team": [f"T{r[2]}" for r in rows],
            "base": base,
            "junk": rng.standard_normal(n),
            "y": y,
            "kickoff": kickoff,
            "as_of": [k - timedelta(hours=1) for k in kickoff],
        }
    )
    source = table.select("season", "week", "team", "as_of", value=pl.Series(x))
    for rel, frame in ((TABLE, table), (SOURCE, source)):
        (tmp_path / rel).parent.mkdir(parents=True)
        frame.write_parquet(tmp_path / rel)
    return tmp_path


def card(**over):
    out = {
        "id": "T1",
        "question": "does x help?",
        "kind": "columns",
        "target": {"table": TABLE, "key": ["season", "week", "team"], "y": "y"},
        "baseline": ["base"],
        "add": [
            {
                "name": "x",
                "source": SOURCE,
                "column": "value",
                "as_of": "as_of",
                "on": {"season": "season", "week": "week", "team": "team"},
                "missing": 0,
            }
        ],
        "seasons": {"train_from": 2019, "test": [2020, 2021], "exam": [2022]},
        "unit": "team",
        "effect": 0.03,
        "odds": {"claude": 0.5, "middle": 0.02, "range": [-0.01, 0.1]},
    }
    out.update(over)
    return out


def go(world, spec, **kw):
    path = world / f"{spec.get('id', 'card')}.yaml"
    path.write_text(yaml.safe_dump(spec), encoding="utf-8")
    kw.setdefault("plants", 8)
    return kit.run(path, world / "log.jsonl", world / "reports", root=world, **kw)


@pytest.mark.parametrize(
    "over, why",
    [
        ({"odds": {}}, "no odds"),
        ({"seasons": {"train_from": 2019, "test": [2024, 2025]}}, "stay closed"),
        ({"seasons": {"train_from": 2019, "test": [2021], "exam": [2020]}}, "exam seasons"),
        ({"kind": "cause"}, "can't run"),
    ],
)
def test_refuses_the_card(world, over, why):
    row = go(world, card(**over))
    assert row["verdict"] == "refused" and why in row["why"]
    assert "gain" not in row


def test_stamp_after_kickoff_is_refused_and_at_kickoff_is_not(world):
    src = pl.read_parquet(world / SOURCE)
    src.with_columns(as_of=pl.col("as_of") + pl.duration(hours=1)).write_parquet(world / SOURCE)
    assert go(world, card())["verdict"] == "pass"
    src.with_columns(as_of=pl.col("as_of") + pl.duration(hours=2)).write_parquet(world / SOURCE)
    row = go(world, card())
    assert row["verdict"] == "refused" and "after kickoff" in row["why"]


def test_unversioned_and_repeated_keys_are_refused(world):
    bad = card()
    bad["add"][0]["source"] = "outputs/s/history.parquet"
    assert "version folder" in go(world, bad)["why"]
    src = pl.read_parquet(world / SOURCE)
    pl.concat([src, src.head(1)]).write_parquet(world / SOURCE)
    assert "two rows" in go(world, card())["why"]


def test_a_season_with_no_values_is_refused(world):
    src = pl.read_parquet(world / SOURCE)
    src.filter(pl.col("season") > 2019).write_parquet(world / SOURCE)
    row = go(world, card())
    assert row["verdict"] == "refused" and "2019" in row["why"]


def test_a_real_column_passes_and_noise_does_not(world):
    row = go(world, card())
    assert row["verdict"] == "pass" and row["beaten"] == 19 and row["power"] >= kit.SEEN
    assert set(row["by_season"]) == {"2020", "2021"}  # the exam season stayed out
    assert "It helps" in (world / "reports" / "T1.md").read_text(encoding="utf-8")
    noise = go(world, card(id="T2", add=[{"name": "junk"}]))
    assert noise["verdict"] == "fail" and noise["lo"] <= 0


def test_stops_before_the_real_answer_when_it_cannot_see(world):
    row = go(world, card(effect=0.0005))
    assert row["verdict"] == "cannot_see" and row["power"] < kit.SEEN
    assert "gain" not in row and "by_season" not in row


def test_exam_needs_a_pass_and_is_read_once(world):
    assert "after this exact card passed" in go(world, card(), exam=True)["why"]
    assert go(world, card())["verdict"] == "pass"
    edited = card(effect=0.04)
    assert "after this exact card passed" in go(world, edited, exam=True)["why"]
    first = go(world, card(), exam=True)
    assert first["verdict"] == "pass" and set(first["by_season"]) == {"2022"}
    assert "already read" in go(world, card(), exam=True)["why"]


def test_every_try_is_logged(world):
    go(world, card(odds={}))
    go(world, card(effect=0.0005))
    go(world, card())
    log = [json.loads(x) for x in (world / "log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["verdict"] for r in log] == ["refused", "cannot_see", "pass"]


def test_one_fit_per_group(world):
    d = pl.read_parquet(world / TABLE).with_columns(
        pos=pl.when(pl.col("team") < "T2").then(pl.lit("a")).otherwise(pl.lit("b")),
        _unit=pl.col("team"),
    )
    out = kit.walk(d, ["base"], [2020], "y", {"by": "pos", "side_dummy": False})
    assert out["team"].equals(d["team"])  # row order kept
    one = kit.walk(
        d.filter(pl.col("pos") == "a"), ["base"], [2020], "y", {"by": None, "side_dummy": False}
    )
    assert np.allclose(
        out.filter(pl.col("pos") == "a")["pred"].drop_nulls(), one["pred"].drop_nulls()
    )
