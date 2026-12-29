# ruff: noqa: E501
"""VOE job values version 4: a targeted pass is half the passer's and half the receiver's (decision
0151, the CEO 2026-12-28). Versions 1 to 3 pay it twice, once to each.

A targeted pass is a pass play, not a sack, with a passer and a named receiver (interceptions
included). Each man gets half of the play's `sresid`, its value over what the situation expects, so
the two add up to the play. Everything else (sacks, scrambles and quarterback runs, passes with no
named target, runs, defense, the shrink constants) is version 3's. Half each is the fallback of
`projects/voe/pass_share`: it was not shown to be better than another share.

It sits beside the old code and changes none of it: `player_opportunity` runs `values.epa_xn`,
`values.value` and `values.K` for its own inputs.

    python -m pcf.experts.voe.half_each            # save version 4's history as a new run
"""

from __future__ import annotations

import polars as pl

from pcf.config import get_config
from pcf.experts.voe import absence as A
from pcf.experts.voe import data as D
from pcf.experts.voe import ladder as L
from pcf.experts.voe import line as LN
from pcf.experts.voe import run as R
from pcf.experts.voe import values as V

c = pl.col
SHARE = 0.5  # the passer's part of a targeted pass; the receiver gets the rest
JOB_ID = {"qb": "passer_player_id", "receiver": "receiver_player_id"}


def targeted() -> pl.Expr:
    return (
        (c("pass") == 1)
        & (c("sack").fill_null(0) == 0)
        & c("passer_player_id").is_not_null()
        & c("receiver_player_id").is_not_null()
    )


def credit(p: pl.DataFrame, col: str = "sresid") -> pl.DataFrame:
    """The pass plays with what each man is credited: adds `qb_credit` and `receiver_credit`, null
    where there is no such man."""
    two = targeted()
    return p.filter(c("pass") == 1).with_columns(
        qb_credit=pl.when(two)
        .then(SHARE * c(col))
        .when(c("passer_player_id").is_not_null())
        .then(c(col)),
        receiver_credit=pl.when(two)
        .then((1 - SHARE) * c(col))
        .when(c("receiver_player_id").is_not_null())
        .then(c(col)),
    )


def pass_tables(p: pl.DataFrame, col: str = "sresid") -> dict[str, pl.DataFrame]:
    """Raw (x, n) per player-season for the two pass jobs, shared. `n` is version 3's."""
    x = credit(p, col)
    return {job: V.epa_xn(x, who, f"{job}_credit") for job, who in JOB_ID.items()}


class Inputs(L.Inputs):
    """The ladder's inputs with the passer's and receiver's tables shared. The `near` tables
    (completions and catch yards over expected) aren't the play's value and stay."""

    def __init__(self, p: pl.DataFrame, on_field: pl.DataFrame):
        super().__init__(p, on_field)
        shared = pass_tables(p)
        for (near, _), tables in self.raw.items():
            if not near:
                tables.update(shared)


def history(inp: L.Inputs, known: pl.DataFrame) -> pl.DataFrame:
    """The player-season table of `run.history` from these inputs, with the lineman rows the build
    publishes (run credit split evenly)."""
    linemen = LN.linemen(inp.p, inp.on)
    return R.history(inp, {"lines": {"even": LN.value(LN.credited(linemen, "even"))}}, known)


def main() -> None:
    """Version 4's history as a new run. The published outcomes cache is read, never written."""
    from pcf.core import tracking

    d = D.load()
    p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
    table = history(Inputs(p, d["on_field"]), d["known"])
    with tracking.attempt(R.PROJECT, train_end=table["train_end"].max(), name="voe-retro v4 half each",
                          params={"pass_share": SHARE, "seasons": "2016-2024"}) as run:  # fmt: skip
        folder = get_config().zone("outputs") / R.PROJECT / run.info.run_id
        folder.mkdir(parents=True, exist_ok=True)
        table.write_parquet(folder / "history.parquet")
        A.table(d["known"]).write_parquet(folder / "team_absence_retro.parquet")
        print(f"history: {folder / 'history.parquet'} ({table.height:,} rows); run {run.info.run_id}")


if __name__ == "__main__":
    main()
