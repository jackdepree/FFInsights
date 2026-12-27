"""The leakage checks on team-capital's rows: build them from data with everything after the
moment deleted, and from shares that stop at the last finished season. Features must not move.

    PYTHONPATH=src uv run python projects/team-capital/leak.py
"""

import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl
from polars.testing import assert_frame_equal

sys.path.insert(0, str(Path(__file__).parent))
import run_common as R
import score as S

from pcf.data.gateway import Gateway, stored_outputs
from pcf.experts.team_capital import fit as F
from pcf.experts.team_capital import panel as P

c = pl.col
YEARS = (2019, 2022, 2024)


class Cut:
    """A source with every row known after `at` deleted."""

    def __init__(self, source, at: datetime):
        self.source, self.at = source, at

    def part(self, name: str, part: str) -> pl.DataFrame:
        return self.source.part(name, part).filter(c("known_at") <= self.at)


def cut_gateway(full: Gateway, at: datetime) -> Gateway:
    source = Cut(R.Layered(), at)
    return Gateway(source, full.calendar,
                   outputs=lambda i, v: stored_outputs(i, v).filter(c("as_of") <= at))  # fmt: skip


def same(a: pl.DataFrame, b: pl.DataFrame, columns: list[str], what: str) -> None:
    keys = ["gsis_id"]
    assert_frame_equal(a.select(keys + columns).sort(keys), b.select(keys + columns).sort(keys),
                       check_exact=False, abs_tol=1e-9)  # fmt: skip
    print(f"ok {what}: {a.height} rows, {len(columns)} columns")


def main() -> None:
    full, shares, birth = R.gateway(), R.shares(), R.birth()
    for year in YEARS:
        past = shares.filter(c("season") < year).with_columns(
            yraw=pl.when(c("season") == year - 1).then(None).otherwise(c("yraw"))
        )
        whole = P.a_rows(shares, full, range(year, year + 1))
        march = datetime(year, 3, 1, tzinfo=UTC)
        cut = P.a_rows(past, cut_gateway(full, march), range(year, year + 1))
        same(whole, cut, ["pos", "aging", "prior_share", "age", "yrs",
                          *[f"m_{k}" for k in S.PAY]], f"A March {year}, data after 1 March deleted")  # fmt: skip
        cut = P.a_rows(past, cut_gateway(full, P.kickoff(year, full)), range(year, year + 1))
        same(whole, cut, ["aging", *[f"e_{k}" for k in S.PAY]],
             f"A eve {year}, data after kickoff deleted")  # fmt: skip
        players = whole.select("gsis_id", position="pos", group="pos", Y="Y")
        every = P.b_rows(shares, birth, full, range(year, year + 1), players=players)
        cut = P.b_rows(past, birth, cut_gateway(full, march), range(year, year + 1), players=players)
        columns = [k for k in (*S.B_COLS, "war_rank_1", "top3") if k not in ("group_code",)]
        same(every, cut, list(dict.fromkeys(columns)), f"B features {year}, data after 1 March deleted")

    # the test season's own outcomes, scrambled, don't move its forecasts
    a = R.a_panel()
    y = a["y"].to_numpy().copy()
    season, _, aging, m, _, _ = S.a_arrays(a)
    x = np.column_stack([aging, m])
    first = F.ols_walk(x, y, season, [2024])
    y[season >= 2024] = np.random.default_rng(0).permutation(y[season >= 2024])
    assert np.allclose(first[season == 2024], F.ols_walk(x, y, season, [2024])[season == 2024])
    b = S.b_frame(R.b_panel().filter(c("between")))
    y, season = b["y"].to_numpy().copy(), b["Y"].to_numpy()
    first = F.trees_walk(S.filled(b, S.B_COLS), y, season, [2024], fits=2)
    y[season >= 2024] = np.random.default_rng(0).permutation(y[season >= 2024])
    again = F.trees_walk(S.filled(b, S.B_COLS), y, season, [2024], fits=2)
    assert np.allclose(first[season == 2024], again[season == 2024])
    print("ok test-season outcomes scrambled: same forecasts")


if __name__ == "__main__":
    main()
