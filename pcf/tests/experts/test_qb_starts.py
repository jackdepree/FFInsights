"""The quarterback flags a Saturday forecast can read (`pcf.experts.qb_starts`), the flat shifts
on flagged rows (`pcf.baselines.common`) and the QB rushing row's moment form (night batch N28)."""

from datetime import UTC, datetime, timedelta

import numpy as np
import polars as pl
import pytest

from pcf.baselines.common import MIN_FLAGGED, fit_shifts, shifts
from pcf.composites.player_opportunity import qb
from pcf.experts import qb_starts as Q
from pcf.experts.war import seat

c = pl.col
T0 = datetime(2023, 9, 1, tzinfo=UTC)


def _kick(week: int) -> datetime:
    return T0 + timedelta(weeks=week)


def _tg(starters: list[str]) -> pl.DataFrame:
    """One team's season: a game a week, its starter known at kickoff."""
    return pl.DataFrame(
        {
            "game_id": [f"2023_{w}" for w in range(1, len(starters) + 1)],
            "team": "A",
            "season": 2023,
            "week": list(range(1, len(starters) + 1)),
            "game_type": "REG",
            "qb_id": starters,
            "pregame_known_at": [_kick(w) for w in range(1, len(starters) + 1)],
        }
    )


def _pg(starters: list[str], out_week: int | None = None) -> pl.DataFrame:
    """Both QBs on every week's roster; `starter` throws 30 a game; "one" ruled Out for
    `out_week`, known the day before."""
    rows = []
    for w, who in enumerate(starters, 1):
        for pid in ("one", "two"):
            hurt = pid == "one" and w == out_week
            rows.append(
                {
                    "gsis_id": pid,
                    "game_id": f"2023_{w}",
                    "known_at": _kick(w) - timedelta(days=4),
                    "on_roster": True,
                    "report_status": "Out" if hurt else None,
                    "injury_known_at": _kick(w) - timedelta(days=1) if hurt else None,
                    "attempts": 30 if pid == who else 0,
                    "sacks_suffered": 0,
                    "stats_known_at": _kick(w) + timedelta(days=1) if pid == who else None,
                }
            )
    return pl.DataFrame(rows)


def _targets(weeks: list[int]) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "game_id": [f"2023_{w}" for w in weeks],
            "team": "A",
            "season": 2023,
            "week": weeks,
            "moment": [_kick(w) - timedelta(hours=18) for w in weeks],
        }
    )


def test_flags_see_an_out_starter_before_kickoff_and_count_four_games():
    starters = ["one"] * 3 + ["two"] * 5
    got = Q.flags(_tg(starters), _pg(starters, out_week=4), _targets(list(range(2, 9))))
    by = {r["game_id"]: r for r in got.iter_rows(named=True)}
    assert by["2023_3"]["qb_changed"] == 0 and by["2023_3"]["backup_few"] == 0
    # week 4: "one" is ruled out, so the change is known the day before; the backup is unnamed
    assert by["2023_4"]["qb_changed"] == 1 and by["2023_4"]["backup_few"] == 1
    # weeks 5-7 are the change's second to fourth games; week 8 is past it
    assert [by[f"2023_{w}"]["qb_changed"] for w in range(5, 9)] == [1, 1, 1, 0]
    # "two" has 30 dropbacks before week 5 and 120 before week 8 (season's most-started by then)
    assert by["2023_5"]["backup_few"] == 1 and by["2023_5"]["backup_seen"] == 0
    assert by["2023_8"]["backup_few"] == 0 and by["2023_8"]["backup_seen"] == 0


def test_flags_never_read_the_games_own_starter():
    starters = ["one"] * 4
    swapped = ["one"] * 3 + ["two"]
    a = Q.flags(_tg(starters), _pg(starters), _targets([4]))
    b = Q.flags(_tg(swapped), _pg(starters), _targets([4]))
    assert a.equals(b) and a["qb_changed"][0] == 0


def test_shifts_need_enough_flagged_rows_and_use_only_them():
    n = MIN_FLAGGED
    train = pl.DataFrame({"f": [1.0] * n + [0.0] * n, "g": [1.0] * (n - 1) + [0.0] * (n + 1)})
    resid = np.r_[np.full(n, 0.5), np.full(n, -3.0)]
    fitted = fit_shifts(train.with_columns(weight=pl.lit(1.0)), resid, ["f", "g"])
    assert fitted["f"] == pytest.approx(0.5) and fitted["g"] == 0.0
    out = shifts(pl.DataFrame({"f": [1.0, 0.0], "g": [1.0, 1.0]}), fitted)
    assert out == pytest.approx([0.5, 0.0])


def test_the_moments_qb_row_reads_earlier_weeks_only():
    games = pl.DataFrame(
        {
            "gsis_id": ["a", "a", "b", "a", "a"],
            "game_id": ["p1", "n1", "p1", "n2", "n3"],
            "season": [2022, 2023, 2022, 2023, 2023],
            "week": [1, 1, 1, 2, 3],
            "carries": [4, 6, 2, 30, 0],
            "rushing_yards": [20, 30, 5, 100, 0],
        }
    )
    rows = pl.DataFrame(
        {"gsis_id": ["a"], "game_id": ["n2"], "season": [2023], "week": [2], "part_play": [0.5]}
    )
    got = qb.moment_row(rows, games, k=2)["carries"][0]
    # his 2 earlier games (4, 6) pulled toward 2022's average QB (3) by 2 / (2 + 2), times 0.5
    assert got == pytest.approx(0.5 * (0.5 * 5 + 0.5 * 3))


def _with_depth(pg: pl.DataFrame, depth: dict[str, int]) -> pl.DataFrame:
    return pg.with_columns(
        team=pl.lit("A"),
        position=pl.lit("QB"),
        depth_position=pl.lit("QB"),
        depth=c("gsis_id").replace_strict(depth, return_dtype=pl.Int64),
    )


def _expected(starters, pg, weeks, chart=True) -> list[str]:
    got = Q.expected_starters(_tg(starters), pg, _targets(weeks), chart=chart)
    return got.sort("moment")["expected"].to_list()


def test_the_expected_starter_is_the_last_one_unless_out_and_the_chart_opens_a_season():
    starters = ["one", "one", "one", "two", "two"]
    pg = _with_depth(_pg(starters, out_week=4), {"one": 2, "two": 1})
    # week 1: no game yet, so the depth chart; weeks 2-3: the last starter, chart or not;
    # week 4: "one" is ruled out; week 5: the last starter again
    assert _expected(starters, pg, [1, 2, 3, 4, 5]) == ["two", "one", "one", "two", "two"]
    # without the chart, week 1 has no dropbacks to rank by: the tie goes to the id
    assert _expected(starters, pg, [1, 2], chart=False) == ["one", "one"]


def test_the_expected_starter_never_reads_the_games_own_starter():
    starters = ["one"] * 4
    pg = _with_depth(_pg(starters), {"one": 1, "two": 2})
    swapped = ["one"] * 3 + ["two"]
    assert _expected(starters, pg, [4]) == _expected(swapped, pg, [4]) == ["one"]


def test_a_seats_value_is_the_games_own_row_else_an_earlier_one_else_zero():
    values = pl.DataFrame(
        {
            "game_id": ["g1", "g2", "g3"],
            "team": "A",
            "gsis_id": ["one", "one", "two"],
            "as_of": [_kick(1), _kick(2), _kick(3)],
            "mean": [1.0, 2.0, 5.0],
        }
    )
    expected = pl.DataFrame(
        {
            "game_id": ["g2", "g3", "g4"],
            "team": "A",
            "expected": ["one", "one", "nobody"],
            "moment": [_kick(2), _kick(3), _kick(4)],
        }
    )
    got = seat.value_for(expected, values).sort("moment")["qb"].to_list()
    # g2 lists him: its own row. g3 lists "two": his latest earlier row. g4: no row at all
    assert got == [2.0, 2.0, 0.0]
