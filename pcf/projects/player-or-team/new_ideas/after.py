# ruff: noqa: E501
"""AFTER the results, exploratory, changes no verdict: the football sanity check. VOE's LB group holds
edge rushers beside off-ball linebackers, and DL holds tackles beside ends. The same link, centred on
the roster position (the season's most common) in place of the group. Writes after_positions.csv."""

from __future__ import annotations

import polars as pl

import common as C
from ideas import BY_ID

c = pl.col


def main() -> None:
    d = C.Data()
    fine = (
        pl.read_parquet(C.DATA / "interim" / "voe" / "on_field.parquet", columns=["game_id", "gsis_id", "position"])
        .with_columns(season=c("game_id").str.slice(0, 4).cast(pl.Int32))
        .filter((c("season") <= 2024) & c("position").is_not_null())
        .group_by("gsis_id", "season", "position").len()
        .sort("len", "position", descending=True).unique(["gsis_id", "season"], keep="first", maintain_order=True)
        .select("gsis_id", "season", "position")
    )  # fmt: skip
    rows = []
    for idea_id in ("I1222", "I1223", "I1224", "I1225"):
        idea = BY_ID[idea_id]
        t = C.idea_tables(d, idea)[0].join(fine, on=["gsis_id", "season"], how="left")
        assert t["position"].null_count() == 0
        keep = t.group_by("position").len().filter(c("len") >= 30)["position"]
        t = t.filter(c("position").is_in(keep.to_list()))
        for label, x in (("as tested (group)", t), ("centred on roster position", t.with_columns(pos=c("position")))):
            point, boots = C.idea_link([x], 1000)
            lo, hi = pl.Series(boots).quantile(0.05), pl.Series(boots).quantile(0.95)
            rows.append({"idea": idea_id, "reading": label, "link": point, "lo": lo, "hi": hi, "pairs": x.height})
    out = pl.DataFrame(rows)
    out.write_csv(C.HERE / "after_positions.csv", float_precision=5)
    with pl.Config(tbl_rows=20, fmt_str_lengths=40):
        print(out)


if __name__ == "__main__":
    main()
