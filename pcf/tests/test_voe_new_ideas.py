# ruff: noqa: E501
"""Leak tests for projects/player-or-team/new_ideas: what is read for season s uses season s only
(except the target, s+1), and the ranking program never pairs an ingredient with a later value.
The test on real data is skipped where the shared data or caches are missing."""

import sys
from pathlib import Path

import polars as pl
import pytest

PCF = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PCF / "projects" / "player-or-team" / "new_ideas"))

import common as C  # noqa: E402
from ideas import BY_ID  # noqa: E402

c = pl.col


class Toy:
    """60 receivers over 2016-2018; `bump` changes every row after `after`."""

    pair = C.pair_table

    def __init__(self, after: int = 9999, bump: float = 0.0):
        ids = [f"p{i:02d}" for i in range(70)]
        rows = [(g, s, w, i) for i, g in enumerate(ids) for s in (2016, 2017, 2018) for w in (1, 2)]
        base = pl.DataFrame(rows, schema=["gsis_id", "season", "week", "i"], orient="row").with_columns(
            c("season", "week").cast(pl.Int32),
            late=pl.when(c("season") > after).then(bump).otherwise(0.0),
        )
        self.jobw = base.select("gsis_id", "season", "week", job=pl.lit("receiver"), x=c("i") * 0.1 + c("late"), n=pl.lit(40.0))
        self.players = base.select("gsis_id", "season", "week", tgt_rt=c("i") % 7 + c("late"), routes=pl.lit(80.0))
        one = base.unique(["gsis_id", "season"]).sort("gsis_id", "season")
        self.published = one.select("gsis_id", "season", job=pl.lit("receiver"), value=c("i") * 0.01 + c("late"), chances=pl.lit(80.0))
        self.groups = one.select("gsis_id", "season", pos=pl.lit("WR"))
        self.teams = one.select("gsis_id", "season", team=pl.lit("AAA"))

    job_rates = C.Data.job_rates
    ingredient = C.Data.ingredient


def test_only_the_target_reads_the_next_season():
    idea = BY_ID["I1227"]
    a = C.pair_table(Toy(), idea, "receiver").filter(c("season") == 2016)
    b = C.pair_table(Toy(after=2016, bump=5.0), idea, "receiver").filter(c("season") == 2016)
    for col in ("A", "V", "R"):
        assert a[col].to_list() == b[col].to_list(), col
    assert a["Y"].to_list() != b["Y"].to_list()


def test_ranking_program_never_pairs_ingredient_with_later_value():
    path = PCF / "projects" / "player-or-team" / "new_ideas" / "rank.py"
    if not path.exists():
        pytest.skip("rank.py not written yet")
    source = path.read_text(encoding="utf-8")
    for banned in ("pair_table", "idea_tables", "idea_link", "Cells", "link_core.link(", "core.link(", "tables_for"):
        assert banned not in source, banned


@pytest.mark.skipif(not (C.CACHE / "job_weeks.parquet").exists(), reason="needs the shared data and caches")
@pytest.mark.parametrize("season", [2018, 2021])
def test_published_values_use_no_later_plays(season):
    from pcf.experts.voe import values as V

    want = C.published().filter(c("season") == season)
    for job, t in C.job_tables(*C.voe_inputs(season)).items():
        got = V.value(t, V.K[job], job in C.POOLED).filter(c("season") == season)
        j = want.filter(c("job") == job).join(got.select("gsis_id", "v"), on="gsis_id", how="left")
        assert j["v"].null_count() == 0
        assert float((j["value"] - j["v"]).abs().max()) < 1e-9, job
