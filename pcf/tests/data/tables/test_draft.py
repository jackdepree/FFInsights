"""draft_pick and contract: keys, known_at, and no hindsight columns."""

import polars as pl

from pcf.data.schemas import check_part
from pcf.data.tables.draft import contract_rows, draft_pick_rows
from pcf.data.timeline import calendar

from ..timeline.toy import OFFSEASON, SEASON, utc

CAL = calendar(SEASON.with_columns(old_game_id=pl.col("game_id") + "_old"), OFFSEASON)


def test_draft_picks_are_coded_dated_and_carry_no_career_summaries():
    raw = pl.DataFrame({
        "season": [2025], "round": [1], "pick": [1], "team": ["OAK"], "gsis_id": ["a"],
        "pfr_player_id": ["p"], "position": ["QB"], "age": [22], "college": ["X"],
        "probowls": [5], "car_av": [True],
    })  # fmt: skip
    out = draft_pick_rows(raw, CAL)
    check_part(out, "draft_pick", "pick")
    assert out["team"].item() == "LV"
    assert not {"probowls", "car_av"} & set(out.columns)
    assert out["known_at"].item() < utc(2025, 6, 2)


def test_contracts_read_nicknames_and_are_dated_like_the_draft():
    raw = pl.DataFrame({
        "gsis_id": ["a", "b", None], "year_signed": [2025, 2025, 2025],
        "team": ["NYJ/GB", "Raiders", "Jets"], "years": [3, 1, 1], "value": [1.0, 2.0, 3.0],
        "apy": [1.0, 2.0, 3.0], "guaranteed": [0.0, 0.0, 0.0],
    })  # fmt: skip
    out = contract_rows(raw, CAL)
    check_part(out, "contract", "signed")
    assert out.sort("gsis_id")["team"].to_list() == ["NYJ/GB", "LV"]
