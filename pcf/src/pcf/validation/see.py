# ruff: noqa: E501
"""The cheap first step before a card is finished: can a gain of this size be seen on this table?

    python -m pcf.validation.see --table REL --y actual --baseline COL [COL ...] --train-from 2018 \\
        --seasons 2021 2022 2023 2024 --effect 0.005 [--unit team] [--by side] [--where side=d]

The kit's planted check with a column of random numbers in the added column's place, so no idea's
answer is read. It logs a `see` line in the audit events."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.validation import audit, kit


def can_see(
    table: str,
    y: str,
    baseline: Sequence[str],
    seasons: Sequence[int],
    effect: float,
    train_from: int,
    root: Path,
    log: Path | None = None,
    unit: str = "team",
    by: str | None = None,
    where: dict | None = None,
    key: Sequence[str] = ("season", "week", "team"),
    plants: int = kit.PLANTS,
    seed: int = 1,
    id: str | None = None,
) -> dict:
    """{power, rows, ...}: how often the pass rule finds a planted effect of `effect`."""
    card = kit.check_card(
        {
            "id": id or "see",
            "question": "can we see it?",
            "kind": "columns",
            "target": {"table": table, "key": list(key), "y": y, "where": where},
            "baseline": list(baseline),
            "add": [{"name": "_random", "column": baseline[0]}],
            "seasons": {"train_from": train_from, "test": list(seasons)},
            "unit": unit,
            "effect": effect,
            "odds": {"claude": 0.5, "middle": effect, "range": [-effect, 3 * effect]},
            "model": {"by": by},
        }
    )
    used: list[dict] = []
    d, base, add = kit.build(card, root, card["seasons"]["test"], used)
    d = d.with_columns(pl.Series("_random", np.random.default_rng(seed).standard_normal(d.height)))
    out = {
        "table": table,
        "outcome": y,
        "seasons": list(seasons),
        "effect": effect,
        "rows": d.height,
        "power": kit.power(d, base, add, card, plants),
    }
    if log:
        audit.event(
            log, "see", id=id, inputs=used, plants=plants, seed=seed, code=audit.code_state(), **out
        )
    return out


def main(argv: Sequence[str] | None = None) -> int:
    a = argparse.ArgumentParser(description="Can a gain of this size be seen? No idea is tested.")
    a.add_argument("--table", required=True)
    a.add_argument("--y", required=True)
    a.add_argument("--baseline", nargs="+", required=True)
    a.add_argument("--seasons", type=int, nargs="+", required=True)
    a.add_argument("--effect", type=float, required=True)
    a.add_argument("--train-from", type=int, required=True)
    a.add_argument("--unit", default="team")
    a.add_argument("--key", nargs="+", default=["season", "week", "team"])
    a.add_argument("--by")
    a.add_argument("--where", nargs="*", default=[], help="column=value")
    a.add_argument("--id")
    home = Path(__file__).resolve().parents[3] / "projects" / "autopilot"
    a.add_argument("--log", type=Path, default=home / "results.jsonl")
    x = a.parse_args(argv)
    where = dict(w.split("=", 1) for w in x.where) or None
    root = get_config().zone("outputs").parent
    r = can_see(
        x.table,
        x.y,
        x.baseline,
        x.seasons,
        x.effect,
        x.train_from,
        root,
        x.log,
        x.unit,
        x.by,
        where,
        x.key,
        id=x.id,
    )
    verdict = "can be seen" if r["power"] >= kit.SEEN else "can't be seen"
    print(
        f"planted {x.effect:.2%} found {r['power']:.0%} of the time on {r['rows']:,} rows: {verdict}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
