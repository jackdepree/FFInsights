"""The sealed-season guard (decision 0079)."""

from __future__ import annotations

import pandas as pd
import polars as pl
import pytest

from pcf.core import seal as S


def _frame(last: int) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "season": [last - 1, last],
            "game_id": [f"{last - 1}_01_A_B", f"{last}_01_A_B"],
            "x": [1, 2],
        }
    )


def test_check_raises_on_the_sealed_season() -> None:
    y = S.sealed_year()
    with pytest.raises(S.SealedSeason):
        S.check(_frame(y))
    with pytest.raises(S.SealedSeason):
        S.check(_frame(y).to_pandas())
    assert S.check(_frame(y - 1)).height == 2


def test_check_reads_game_ids_without_a_season_column() -> None:
    y = S.sealed_year()
    with pytest.raises(S.SealedSeason):
        S.check(_frame(y).drop("season"))


def test_seal_guards_script_reads(tmp_path) -> None:
    y = S.seal()
    try:
        p = tmp_path / "t.parquet"
        _frame(y).write_parquet(p)
        with pytest.raises(S.SealedSeason):
            pl.read_parquet(p)
        with pytest.raises(S.SealedSeason):
            pl.scan_parquet(p).collect()
        with pytest.raises(S.SealedSeason):
            pd.read_parquet(p)
        assert pl.scan_parquet(p).filter(pl.col("season") < y).collect().height == 1
        assert S.seal() == y  # idempotent
    finally:
        S.unseal()
    assert pl.read_parquet(p).height == 2
