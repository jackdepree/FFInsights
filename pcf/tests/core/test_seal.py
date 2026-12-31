"""The sealed-season guard (decisions 0079, 0158), on a made-up schedule."""

from __future__ import annotations

import pandas as pd
import polars as pl
import pytest

from pcf.core import seal as S

from . import vault_world as W

c = pl.col


@pytest.fixture(autouse=True)
def today(monkeypatch):
    W.use(monkeypatch)  # 2026-12-29: 2025 Weeks 1-16 are open


def _frame(last: int, week: int = 17) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "season": [last - 1, last],
            "week": [1, week],
            "game_id": [f"{last - 1}_01_A_B", f"{last}_{week:02d}_A_B"],
            "x": [1, 2],
        }
    )


def _both(frame: pl.DataFrame) -> list:
    return [frame, frame.to_pandas()]


def test_open_weeks_of_the_vault_season_pass():
    for frame in _both(_frame(2025, week=16)):
        assert len(S.check(frame)) == 2
    assert S.check(_frame(2025, week=16).drop("season", "week")).height == 2


@pytest.mark.parametrize(
    ("season", "week"), [(2025, 17), (2025, 19), (2025, 0), (2025, None), (2026, 1), (2027, 1)]
)
def test_check_raises_on_a_sealed_week(season, week):
    frame = pl.DataFrame(
        {"season": [season], "week": [week]}, schema={"season": pl.Int64, "week": pl.Int64}
    )
    for f in _both(frame):
        with pytest.raises(S.SealedSeason):
            S.check(f)


def test_one_sealed_row_in_a_pooled_frame_raises():
    pooled = pl.DataFrame(
        {"season": [2022, 2023, 2025, 2025, 2024], "week": [18, 5, 16, 17, 22]}
    )
    for f in _both(pooled):
        with pytest.raises(S.SealedSeason, match="open through week 16"):
            S.check(f)
    assert S.check(pooled.filter(~((c("season") == 2025) & (c("week") == 17)))).height == 4


def test_a_season_level_row_of_the_vault_season_stays_sealed():
    totals = pl.DataFrame({"season": [2024, 2025], "yards": [1.0, 2.0]})
    for f in _both(totals):
        with pytest.raises(S.SealedSeason, match="rebuild it from the open weeks"):
            S.check(f)
    assert S.check(totals.head(1)).height == 1


def test_check_reads_game_ids_without_a_season_column():
    for gid in ("2025_17_A_B", "2026_01_A_B", "2025_00_A_B"):
        for f in _both(pl.DataFrame({"game_id": ["2024_22_A_B", gid]})):
            with pytest.raises(S.SealedSeason):
                S.check(f)


def test_a_sealed_game_id_raises_even_beside_an_open_week_column():
    frame = pl.DataFrame({"season": [2025], "week": [16], "game_id": ["2025_17_A_B"]})
    with pytest.raises(S.SealedSeason, match="game_id"):
        S.check(frame)


def test_after_the_super_bowl_the_whole_vault_season_passes(monkeypatch):
    W.use(monkeypatch, W.AFTER_SEASON)
    assert S.sealed_year() == 2026
    assert S.check(pl.DataFrame({"season": [2025]})).height == 1
    with pytest.raises(S.SealedSeason):
        S.check(pl.DataFrame({"season": [2026]}))


def test_with_no_schedule_all_of_the_vault_season_is_sealed(monkeypatch):
    monkeypatch.setattr(S.vault, "_load", lambda: (None, None))
    with pytest.raises(S.SealedSeason):
        S.check(_frame(2025, week=1))


def test_seal_guards_script_reads(tmp_path):
    y = S.seal()
    try:
        assert y == 2025
        p = tmp_path / "t.parquet"
        _frame(y).write_parquet(p)
        with pytest.raises(S.SealedSeason):
            pl.read_parquet(p)
        with pytest.raises(S.SealedSeason):
            pl.scan_parquet(p).collect()
        with pytest.raises(S.SealedSeason):
            pd.read_parquet(p)
        assert pl.scan_parquet(p).filter(c("week") <= 16).collect().height == 1
        assert S.seal() == y  # idempotent
    finally:
        S.unseal()
    assert pl.read_parquet(p).height == 2
