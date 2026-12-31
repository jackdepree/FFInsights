"""The project's memory tool: reading, writing and merging rows of the logs."""

import json

import pytest

from pcf.core import brain

IDEAS = """# Ideas

## Open

| # | Idea | Source | How | Odds | Status |
|---|---|---|---|---|---|
| I1 | `cause` **Rushers tire late** (see F1) | a build | snaps | Claude: 40%. Middle 1 | open; home: N1 |

## Graduated

| # | Idea | Result |
|---|---|---|
| I2 | wind hurts kicks | Held: 3 points |

## Killed

| # | Idea | Result |
|---|---|---|
| I3 | turf adds speed | Failed |
"""
HUNCHES = """# Hunches

## The scoreboard

| # | Date | Who | Project | Usual | Bet | CEO | Claude | Tested | Verdict | Size | Real? | Pays? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | 2026 | CEO | war | usual | corners matter | 30% | 40% | how | open | | open | open |

## Tally

| Who | Held | Failed | Unclear | Open |
|---|---|---|---|---|
| CEO | 5 | 6 | 7 | 1 |
"""
FINDINGS = """# Findings

## The table

| # | Finding | Level | Consistent? | Predicts | Holds | Verdict | From |
|---|---|---|---|---|---|---|---|
| F1 | Pressures belong to the rusher | Player | 0.7 | sacks | 2018 | real | [a](war/A.md) |
"""


@pytest.fixture
def logs(tmp_path):
    base = tmp_path / "projects"
    base.mkdir()
    for name, text in (("IDEAS", IDEAS), ("HUNCHES", HUNCHES), ("FINDINGS", FINDINGS)):
        (base / f"{name}.md").write_bytes(text.replace("\n", "\r\n").encode())
    (base / "registry.yaml").write_text(
        "projects:\n- id: war\n  status: done\n  depends_on: [voe]\n"
    )
    return base


def test_recall(logs):
    out = brain.show(["F1", "I9"], where=logs)
    assert "Pressures belong" in out and "pointed to by: I1" in out and "I9: not in the logs" in out
    assert brain.find("rusher pressure", where=logs).startswith("F1")
    assert "I2" not in brain.find("wind tired rushers", only_open=True, where=logs)
    assert "reads: voe" in brain.start("war", where=logs)
    assert brain.check(logs) == []


def test_close_idea_keeps_odds_and_line_endings(logs):
    brain.close("I1", "failed", "Failed: no drop | at all", where=logs)
    raw = (logs / "IDEAS.md").read_bytes()
    assert raw.count(b"\n") == raw.count(b"\r\n")
    row = {r.id: r for r in brain.parse(brain.load(logs / "IDEAS.md"))}["I1"]
    assert row.section == "Killed" and row.line.count("|") == 4 and "Odds 40%." in row.line
    with pytest.raises(ValueError, match="isn't open"):
        brain.close("I1", "held", "again", where=logs)


def test_close_hunch_needs_the_ceos_words_and_moves_the_tally(logs):
    with pytest.raises(ValueError, match="quote"):
        brain.close("H1", "held", "Held", where=logs)
    brain.close("H1", "unclear", 'Unclear, closed after "Merge it"', real="not seen", where=logs)
    assert "| CEO | 5 | 6 | 8 | 0 |" in brain.load(logs / "HUNCHES.md")
    assert brain.check(logs) == []


def test_add_refuses_an_idea_without_odds_or_home(logs):
    item = dict(id="I4", idea="x", source="y", how="z", odds="Claude: 30%", status="open; home: N2")
    with pytest.raises(ValueError, match="odds"):
        brain.add("idea", item | {"odds": "likely"}, logs)
    with pytest.raises(ValueError, match="home"):
        brain.add("idea", item | {"status": "open"}, logs)
    assert brain.add("idea", item, logs) == "I4"
    with pytest.raises(ValueError, match="already used"):
        brain.add("idea", item, logs)
    assert brain.check(logs) == []


def test_ids_are_never_handed_out_twice(tmp_path, monkeypatch):
    monkeypatch.setattr(brain, "used", lambda prefix: 9)
    book = tmp_path / "ids.json"
    assert brain.take("I", 2, "a", book) == ["I10", "I11"]
    assert brain.take("I", 1, "b", book) == ["I12"]
    assert brain.take("D", 1, "b", book) == ["0010"]
    assert [h["who"] for h in json.loads(book.read_text())] == ["a", "b", "b"]


def test_check_sees_trouble(logs):
    path = logs / "FINDINGS.md"
    row = "| F1 | twice | a | b |\n"
    path.write_text(brain.load(path) + row)
    assert len(brain.check(logs)) == 2


def test_merge_rows():
    theirs = IDEAS.replace("snaps", "plays") + "| I5 | new | Failed |\n"
    ours = IDEAS.replace("Held: 3", "Held: 4")
    text, trouble = brain.merge_rows(IDEAS, theirs, ours)
    assert trouble == [] and "| plays |" in text and "| I5 |" in text and "Held: 4" in text
    _, trouble = brain.merge_rows(IDEAS, IDEAS.replace("Held: 3", "Held: 9"), ours)
    assert trouble == ["I2: both changed it"]
    clash = IDEAS + "| I5 | mine | Failed |\n"
    assert brain.merge_rows(IDEAS, theirs, clash)[1] == ["I5: both added it"]


def test_the_real_logs_are_sound():
    assert brain.check() == []
