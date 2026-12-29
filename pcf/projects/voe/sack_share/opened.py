# ruff: noqa: E501
"""The real answers RULES.md allows: H418 (a count) and S1 (the quarterback's share of all sacks)."""

from __future__ import annotations

import json

import common as C
import numpy as np
import polars as pl

c = pl.col


def h418() -> dict:
    s = C.dropbacks().filter((c("season") >= 2022) & (c("sack") == 1) & c("is_qb_fault_sack").is_not_null())
    s = s.with_columns(f=c("is_qb_fault_sack").cast(pl.Float64))
    by = s.group_by("qb").agg(f=c("f").sum(), n=pl.len()).sort("qb")
    f, n = by["f"].to_numpy(), by["n"].to_numpy().astype(float)
    rng = np.random.default_rng(18)
    draws = [f[i].sum() / n[i].sum() for i in (rng.integers(0, len(f), len(f)) for _ in range(5000))]
    big = by.filter(c("n") >= 50).with_columns(share=c("f") / c("n")).sort("share")
    return {"sacks": s.height, "fault": int(f.sum()), "share": float(f.sum() / n.sum()),
            "range_80": np.quantile(draws, [0.1, 0.9]).tolist(),
            "by_season": s.group_by("season").agg(share=c("f").mean(), n=pl.len()).sort("season").to_dicts(),
            "passers_50": {"n": big.height, "quantiles_0_25_50_75_100": [float(big["share"].quantile(q)) for q in (0, 0.25, 0.5, 0.75, 1)]}}  # fmt: skip


def s1() -> dict:
    d = C.outcome("all")
    out = {}
    for name, kw in (("three", {}), ("head coach as caller", {"caller": "hc"}), ("with a lasting team term", {"team": True}),
                     ("two", {"two": True})):  # fmt: skip
        var = C.Cells(d, **kw).fit(d["res"].to_numpy())
        out[name] = {"variances": var, "shares_q_l_c": C.shares(var)}
    err = json.loads((C.OUT / "score.json").read_text())["all"]["errors_80"]
    q = out["three"]["shares_q_l_c"][0]
    out["qb_range_80"] = [q - err[1][0], q - err[0][0]]
    return out


if __name__ == "__main__":
    out = {"H418": h418(), "S1": s1()}
    (C.OUT / "opened.json").write_text(json.dumps(out))
    print(json.dumps(out, indent=1, default=str))
