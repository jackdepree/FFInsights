"""Step 5: the one scoring of the final part, written before any value is read. NOT run until the
strategy chat has reviewed and says so. `python score.py` writes scores.csv."""
from __future__ import annotations

from pathlib import Path

import polars as pl

import models as M

c = pl.col
HERE = Path(__file__).resolve().parent
ON = ["stat", "position", "era", "question"]


def main() -> None:
    values = pl.read_parquet(HERE / "sealed" / "final_values.parquet").select(*ON, "r", "se")
    frozen = pl.read_parquet(HERE / "forecasts.parquet").join(values, on=ON, how="inner")
    rows = []
    for way in ("cold", "warm"):
        f = frozen.filter(c("way") == way)
        for cells, part in (("all final", f), ("never logged", f.filter(c("never_logged")))):
            ref = part.filter(c("model") == "rival").sort(ON)
            r, se, fam = ref["r"].to_numpy(), ref["se"].to_numpy(), ref["family"].to_list()
            a = ref["forecast"].to_numpy()
            floor = float((M.weights(se) * se**2).sum() / M.weights(se).sum())
            for name in M.LADDER:
                m = part.filter(c("model") == name)
                true = m.filter(c("shuffle") == 0).sort(ON)
                pred = true["forecast"].to_numpy()
                gain, lo, hi = M.family_interval(a, pred, r, se, fam)
                wrong = [M.score(a, r, se) - M.score(s.sort(ON)["forecast"].to_numpy(), r, se)
                         for _, s in m.filter(c("shuffle") > 0).group_by("shuffle")]
                rows.append(dict(
                    way=way, cells=cells, n=ref.height, model=name,
                    chosen=bool(true["chosen"][0]), rival_error=M.score(a, r, se),
                    error=M.score(pred, r, se), noise_floor=floor, gain=gain, lo=lo, hi=hi,
                    shuffled_gain_mean=sum(wrong) / len(wrong) if wrong else None,
                    shuffled_at_least_true=sum(g >= gain for g in wrong) if wrong else None))
    out = pl.DataFrame(rows, infer_schema_length=None)
    out.write_csv(HERE / "scores.csv", float_precision=5)
    with pl.Config(tbl_rows=40, tbl_cols=20, tbl_width_chars=220):
        print(out)


if __name__ == "__main__":
    main()
