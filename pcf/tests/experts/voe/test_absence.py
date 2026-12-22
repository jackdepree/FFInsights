"""The lineman-absence term (I510a): starters, who is missing, and the retrospective labels."""

from __future__ import annotations

import polars as pl
import pytest
from polars.testing import assert_frame_equal

from pcf.experts.voe import absence as A


def _world():
    """One team, 8 games, five starters and a backup; one starter sits out two games mid-season."""
    tg = [(f"g{w}", 2020, w, "AAA") for w in range(1, 9)]
    pg = []
    for w in range(1, 9):
        for i in range(5):
            if not (i == 0 and w in (4, 5)):
                pg.append((f"s{i}", f"g{w}", 2020, w, "AAA", "OL", 60))
        pg.append(("backup", f"g{w}", 2020, w, "AAA", "OL", 60 if w in (4, 5) else 1))
        pg.append(("wr", f"g{w}", 2020, w, "AAA", "WR", 60))
    return (
        pl.DataFrame(tg, schema=["game_id", "season", "week", "team"], orient="row"),
        pl.DataFrame(
            pg,
            schema=["gsis_id", "game_id", "season", "week", "team", "position", "offense_snaps"],
            orient="row",
        ),
    )  # fmt: skip


def test_counts_the_games_a_usual_starter_missed():
    tg, pg = _world()
    out = A.ol_absence(tg, pg)
    assert out["ol_starters_missing_retro"].to_list() == [2 / 8]
    assert out["ol_absence_term_retro"][0] == pytest.approx(0.49 * 2 / 8)
    assert_frame_equal(
        out,
        A.ol_absence(
            tg.sample(fraction=1, shuffle=True, seed=1), pg.sample(fraction=1, shuffle=True, seed=2)
        ),
    )


def test_games_after_his_last_one_are_not_missed():
    tg, pg = _world()
    gone = pg.filter(
        ~((pl.col("gsis_id") == "s1") & (pl.col("week") > 6))
    )  # cut or traded after week 6
    assert_frame_equal(A.ol_absence(tg, gone), A.ol_absence(tg, pg))


def test_the_table_says_it_is_not_known_before_kickoff(monkeypatch):
    tg, pg = _world()
    from pcf.experts.line_play import data as LP

    monkeypatch.setattr(LP, "load", {"team_games": tg, "player_games": pg}.__getitem__)
    known = pl.DataFrame({"season": [2020], "known_at": ["2021-02-08"]})
    out = A.table(known)
    assert out["known_before_kickoff"].to_list() == [False]
    assert out["cadence"].to_list() == ["retrospective"] and out["as_of"].to_list() == [
        "2021-02-08"
    ]
    assert all(x.endswith("_retro") for x in out.columns if x.startswith("ol_"))
