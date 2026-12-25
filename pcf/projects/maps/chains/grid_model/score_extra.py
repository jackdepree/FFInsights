"""The extra readings fixed in REVIEW3.md, written before any final value was read. Totals only:
no cell's value or miss is printed or saved, and a family with fewer than MIN_SHOWN cells is
only ever "ahead" or "behind". Writes score_extra.csv. Run once, after score.py."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

import models as M

c = pl.col
HERE = Path(__file__).resolve().parent
ON = ["stat", "position", "era", "question"]
MIN_SHOWN = 15
BIG = "passyards"


def paired(way: str, rival: str, values: pl.DataFrame) -> pl.DataFrame:
    """One row per final cell: the chosen model's forecast `p`, the rival's `a`, r and se."""
    frozen = pl.read_parquet(HERE / "forecasts.parquet").filter(
        (c("way") == way) & (c("shuffle") == 0))
    model = frozen.filter(c("chosen")).select(*ON, "family", p="forecast")
    ref = (pl.read_parquet(HERE / "rival2.parquet") if rival == "rival2"
           else frozen.filter(c("model") == "rival")).select(*ON, a="forecast")
    out = model.join(ref, on=ON).join(values, on=ON).sort(ON)
    assert out.height == model.height == ref.height
    return out


def total(t: pl.DataFrame) -> dict:
    r, se, a, p = (t[k].to_numpy() for k in ("r", "se", "a", "p"))
    gain, lo, hi = M.family_interval(a, p, r, se, t["family"].to_list())
    return dict(cells=t.height, families=t["family"].n_unique(), rival_error=M.score(a, r, se),
                error=M.score(p, r, se), gain=gain, lo=lo, hi=hi)


def main() -> None:
    values = pl.read_parquet(HERE / "sealed" / "final_values.parquet").select(*ON, "r", "se")
    rows = []
    for way, rival in (("cold", "rival"), ("cold", "rival2"), ("warm", "rival")):
        t = paired(way, rival, values)
        add = lambda reading, part, **kw: rows.append(
            dict(way=way, rival=rival, reading=reading, part=part, **kw))
        add("all", "all final", **total(t))
        add("without " + BIG, "all final", **total(t.filter(c("family") != BIG)))
        for q in M.QUESTIONS:
            sub = t.filter(c("question") == q)
            if sub.height >= MIN_SHOWN:
                add("question", q, **total(sub))
        ahead = 0
        for fam in sorted(t["family"].unique()):
            sub = t.filter(c("family") == fam)
            r, se, a, p = (sub[k].to_numpy() for k in ("r", "se", "a", "p"))
            gain = M.score(a, r, se) - M.score(p, r, se)
            ahead += gain > 0
            add("family", fam, cells=sub.height, side="ahead" if gain > 0 else "behind",
                gain=float(gain) if sub.height >= MIN_SHOWN else None)
        add("families ahead", f"{ahead} of {t['family'].n_unique()}", cells=t.height)
    out = pl.DataFrame(rows, infer_schema_length=None)
    out.write_csv(HERE / "score_extra.csv", float_precision=5)
    with pl.Config(tbl_rows=80, tbl_cols=20, tbl_width_chars=220):
        print(out)


if __name__ == "__main__":
    np.seterr(all="raise")
    main()
