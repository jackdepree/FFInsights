# ruff: noqa: E501
"""Replacement level by position for pass jobs (RULES: printed only, nothing ships): a target's
half share, averaged over the men below the floor in the three seasons before (200 targets for a
passer, 50 for a receiver)."""

from __future__ import annotations

import json

import common as C
import polars as pl

c = pl.col


def main() -> None:
    f = C.plays().filter("targeted").with_columns(v=0.5 * c("y"))
    out: dict = {}
    for s in range(2019, 2025):
        w = f.filter(c("season").is_between(s - 3, s - 1))
        row = {}
        for job, role, floor, part in (("QB", "q", 200, w), *[(p, "r", 50, w.filter(c("pos") == p)) for p in ("WR", "TE", "RB")]):
            men = part.group_by(role).agg(v=c("v").sum(), n=pl.len())
            low = men.filter(c("n") < floor)
            row[job] = {"replacement": low["v"].sum() / low["n"].sum(), "players": low.height,
                        "all": part["v"].mean()}  # fmt: skip
        out[s] = row
        print(s, "  ".join(f"{k} {v['replacement']:+.3f} (everyone {v['all']:+.3f})" for k, v in row.items()))
    (C.OUT / "replacement.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
