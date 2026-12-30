"""python -m pytest projects/retro/close_calls/test_reader.py"""

import sys
from pathlib import Path

import polars as pl
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import reader  # noqa: E402


def frame() -> pl.DataFrame:
    rows = [(2023, 18, "REG"), (2024, 22, "POST"), (2025, 1, "REG"), (2025, 16, "REG"), (2025, 17, "REG"), (2025, 19, "POST"), (2025, 3, "POST"), (2026, 1, "REG")]
    return pl.DataFrame(rows, schema=["season", "week", "season_type"], orient="row")


def test_sealed_rows_dropped():
    out = reader.keep(frame(), new=2025, last=16)
    assert out.select("season", "week").rows() == [(2023, 18), (2024, 22), (2025, 1), (2025, 16)]


def test_dry_run_moves_the_seal():
    out = reader.keep(frame(), new=2024)
    assert out.select("season", "week").rows() == [(2023, 18)]


@pytest.mark.parametrize("week", [None, 0])
def test_season_level_new_row_raises(week):
    d = pl.DataFrame({"season": [2024, 2025], "week": [3, week]}, schema={"season": pl.Int32, "week": pl.Int32})
    with pytest.raises(reader.SealError):
        reader.keep(d, new=2025)


def test_new_season_with_no_week_column_raises():
    with pytest.raises(reader.SealError):
        reader.keep(pl.DataFrame({"season": [2025], "value": [1.0]}), new=2025)


def test_week_and_season_from_game_id():
    d = pl.DataFrame({"game_id": ["2024_17_A_B", "2025_16_A_B", "2025_17_A_B", "2026_01_A_B"]})
    assert reader.keep(d, new=2025)["game_id"].to_list() == ["2024_17_A_B", "2025_16_A_B"]


def test_old_mode_keeps_all_of_2024_and_no_2025():
    d = pl.DataFrame({"game_id": ["2024_18_A_B", "2025_01_A_B"]})
    assert reader.keep(d, new=2025, last=0)["game_id"].to_list() == ["2024_18_A_B"]


def test_no_way_to_tell_raises():
    with pytest.raises(reader.SealError):
        reader.keep(pl.DataFrame({"value": [1]}), new=2025)


def test_banned_and_snapshot_reads():
    with pytest.raises(reader.SealError):
        reader.read("raw/nflverse/pfr_season_def")
    with pytest.raises(reader.SealError):
        reader.facts("raw/nflverse/contracts", ["contract_history"])


def test_real_files_stop_at_the_cap():
    """On the default (dry-run) seal, nothing past 2024 Week 16 comes back."""
    if not reader.DATA.exists() or reader.NEW != 2024:
        pytest.skip("needs the data folder and the dry-run seal")
    for d in (reader.schedule(["season", "week", "game_type"]), reader.table("play/ftn", ["season", "game_id"], first=2023)):
        late = d.filter(pl.col("season") >= 2024)
        assert late.filter(pl.col("season") > 2024).height == 0
        week = late["week"] if "week" in late.columns else late["game_id"].str.slice(5, 2).cast(pl.Int32)
        assert week.max() <= 16
