"""The heartbeat: a start line and an end line per run, pushed to the repo, and a push that fails
never stops anything."""

import subprocess
from datetime import UTC, datetime

import pytest

from pcf.core import heartbeat, ledger

T0 = datetime(2026, 12, 12, 17, 0, tzinfo=UTC)


def git(where, *args):
    subprocess.run(["git", "-C", str(where), *args], check=True, capture_output=True)


@pytest.fixture
def clone(tmp_path):
    """A pcf-data stand-in: a bare remote and a clone of it."""
    remote = tmp_path / "remote.git"
    remote.mkdir()
    git(remote, "init", "--bare", "--quiet", "--initial-branch=main")
    seed = tmp_path / "seed"
    git(tmp_path, "clone", "--quiet", str(remote), "seed")
    (seed / "ledger").mkdir()
    (seed / "ledger" / "README.md").write_text("ledger")
    (seed / "replay").mkdir()
    (seed / "replay" / "README.md").write_text("replay")
    for args in (
        ("config", "user.email", "t@example.com"),
        ("config", "user.name", "t"),
        ("add", "."),
        ("commit", "--quiet", "-m", "start"),
        ("push", "--quiet", "origin", "HEAD:main"),
    ):
        git(seed, *args)
    out = ledger.ensure_clone(tmp_path / "pcf-data", str(remote))
    git(out, "config", "user.email", "t@example.com")
    git(out, "config", "user.name", "t")
    return out


def remote_files(clone):
    git(clone, "fetch", "--quiet")
    out = subprocess.run(
        ["git", "-C", str(clone), "ls-tree", "-r", "--name-only", "origin/main"],
        capture_output=True,
        text=True,
        check=True,
    )
    return out.stdout.split()


def test_start_and_end_are_pushed(clone):
    beat = heartbeat.start(2026, "sat", T0, clone=clone)
    assert "ledger/heartbeat/2026/20261212T170000Z_sat.start.json" in remote_files(clone)
    assert beat.end(written=["a/b"], failed={})
    assert "ledger/heartbeat/2026/20261212T170000Z_sat.json" in remote_files(clone)
    [record] = heartbeat.read(2026, clone=clone)
    assert record["finished"] and record["written"] == ["a/b"] and record["label"] == "sat"


def test_a_test_heartbeat_stays_out_of_the_record(clone):
    heartbeat.start(2026, "sat", T0, record="test", clone=clone).end(written=[], failed={})
    assert heartbeat.read(2026, clone=clone) == []
    assert len(heartbeat.read(2026, "test", clone)) == 1
    assert not [f for f in remote_files(clone) if f.startswith("ledger/heartbeat")]


def test_a_run_that_dies_leaves_a_start_with_no_end(clone):
    heartbeat.start(2026, "thu", T0, clone=clone)
    [record] = heartbeat.read(2026, clone=clone)
    assert not record["finished"]


def test_a_push_that_fails_is_carried_by_the_next(clone, monkeypatch):
    monkeypatch.setattr(heartbeat, "RETRY_SECONDS", 0)
    url = subprocess.run(
        ["git", "-C", str(clone), "remote", "get-url", "origin"], capture_output=True, text=True
    ).stdout.strip()
    git(clone, "remote", "set-url", "origin", str(clone / "nowhere"))
    beat = heartbeat.start(2026, "sat", T0, clone=clone)
    assert beat.start_file.exists()
    git(clone, "remote", "set-url", "origin", url)
    assert beat.end(written=[], failed={})
    names = remote_files(clone)
    assert sum("heartbeat/2026" in n for n in names) == 2
