# ruff: noqa: E501
"""Looks made **after** check 3 failed, to say why. Labelled as such: none of them is a candidate,
and none changes the verdict.

    python projects/voe/half_each/after.py
"""

from __future__ import annotations

import polars as pl

from pcf.experts.voe import data as D
from pcf.experts.voe import half_each as H
from pcf.experts.voe import ladder as L
from pcf.experts.voe import rct
from pcf.experts.voe import run as R

c = pl.col


def main() -> None:
    d = D.load()
    p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
    inp3 = L.Inputs(p, d["on_field"])
    inp4 = H.Inputs(p, d["on_field"])
    v3, v4 = L.ship_vals(inp3), L.ship_vals(inp4)

    def offense(vals: dict, cols=("qb", "back", "receiver")) -> rct.Gain:
        return rct.gain(inp3.tr, rct.sums_of(inp3.on, vals), "offense", list(cols))

    base = offense(v3)

    def show(label: str, g: rct.Gain) -> None:
        dd, lo, hi = rct.versus(g, base)
        print(f"{label}: offense {R.fmt(g)}; less version 3 {100 * dd:+.3f} ({100 * lo:+.3f} to {100 * hi:+.3f}); per season {R.per_season(g)}")

    show("version 3", base)
    show("version 4", offense(v4))
    show("version 3 with version 4's receiver values only", offense({**v3, "receiver": v4["receiver"]}))
    show("version 3 with version 4's passer values only", offense({**v3, "qb": v4["qb"]}))

    # the same passer values with each season's average put back where version 3 had it
    mean = lambda v, name: v.group_by("season").agg(**{name: (c("v") * c("n")).sum() / c("n").sum()})
    n = inp3.raw[(False, False)]["qb"].select("gsis_id", "season", "n")
    a, b = (v["qb"].join(n, on=["gsis_id", "season"], how="left").with_columns(c("n").fill_null(0.0)) for v in (v3, v4))
    shift = mean(a, "m3").join(mean(b, "m4"), on="season")
    moved = v4["qb"].join(shift, on="season").select("gsis_id", "season", v=c("v") - c("m4") + c("m3"))
    show("version 4, the passers' season average put back at version 3's", offense({**v4, "qb": moved}))
    print(shift.filter(c("season") <= 2024).sort("season"))

    # the other baseline reading (season's average targeted pass off first)
    two = (c("pass") == 1) & H.targeted()
    m = p.filter(two).group_by("season").agg(m=c("sresid").mean())
    less = p.join(m, on="season", how="left", maintain_order="left").with_columns(
        sresid=pl.when(two).then(c("sresid") - c("m")).otherwise(c("sresid"))
    )
    show("the other reading: average off, then half each", offense(L.ship_vals(H.Inputs(less, d["on_field"]))))


if __name__ == "__main__":
    main()
