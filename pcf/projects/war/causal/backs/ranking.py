"""Backs, 2021-2024, under the credit the rules name (whole runs, by the tie rule: no other credit
passed), with the other credits beside it as a description. Runs only; WAR 7 (with half of catches)
is shown for reference."""

from __future__ import annotations

import common as C
import polars as pl
from sharper import K, pulled, slopes

c = pl.col
NAMED = ["James Conner", "Derrick Henry", "Saquon Barkley", "Josh Jacobs", "Alvin Kamara", "Austin Ekeler",
         "Christian McCaffrey", "Jonathan Taylor", "De'Von Achane", "Devon Achane"]  # fmt: skip
WAR7 = "2793e2786d7645f1a76142f18ca3629c"


def main() -> None:
    x = C.runs()
    st = C.stints(x)
    st = st.join(C.teammate_quality(st), on=["season", "team", "pid"], how="left")
    sv = C.seasons_of(st)
    p = C.pairs(sv)
    fit = slopes(p, {"whole": pulled(p, "whole", "runs"), "gap": pulled(p, "gap", "neff")}, draws=10)
    b1, b2 = fit["whole"][0], fit["gap"][0]
    sv = sv.with_columns(
        s_whole=c("whole") * c("runs") / (c("runs") + K),
        s_gap=c("gap") * c("neff") / (c("neff") + K),
    ).with_columns(both=b1 * c("s_whole") + b2 * c("s_gap"))
    credits = {"whole": "e", "gap": "gap", "adj gap": "gap2", "both": "both"}
    repl = sv.filter(c("runs") >= 50).group_by("season").agg(**{f"r_{k}": c(v).quantile(0.25) for k, v in credits.items()})
    sv = sv.join(repl, on="season").filter(c("season").is_between(2021, 2024))
    t = sv.group_by("pid").agg(
        runs=c("runs").sum(),
        per_run=(c("whole") * c("runs")).sum() / c("runs").sum(),
        gap_run=(c("gap") * c("runs")).sum() / c("runs").sum(),
        **{k: ((c(v) - c(f"r_{k}")) * c("runs")).sum() for k, v in credits.items()},
    )
    war = pl.read_parquet(f"{C.DATA}/outputs/war/{WAR7}/history.parquet").filter((c("group") == "RB") & c("season").is_between(2021, 2024))
    war = war.group_by(pid="gsis_id").agg(war7=c("forward_points").sum())
    names = C.backs().filter(c("season") >= 2021).group_by("pid").agg(name=c("name").first())
    t = t.filter(c("runs") >= 200).join(war, on="pid", how="left").join(names, on="pid")
    order = [*credits, "war7"]
    t = t.with_columns(**{f"rank {k}": c(k).rank("min", descending=True).cast(pl.Int32) for k in order}).sort("whole", descending=True)
    print(f"backs with 200+ runs in 2021-2024: {t.height}. 'both' weights: whole {b1:+.2f}, gap {b2:+.2f} (ranges include zero)")
    cols = ["name", "runs", "per_run", "gap_run", "whole", "rank whole", "rank war7", "rank gap", "rank adj gap", "rank both"]
    fmt = t.select(cols).with_columns(c("per_run").round(3), c("gap_run").round(3), c("whole").round(1))
    pl.Config.set_tbl_rows(60)
    pl.Config.set_tbl_cols(20)
    pl.Config.set_tbl_width_chars(200)
    pl.Config.set_tbl_hide_dataframe_shape(True)
    pl.Config.set_tbl_formatting("ASCII_MARKDOWN")
    pl.Config.set_tbl_hide_column_data_types(True)
    print("\n## The named backs")
    print(fmt.filter(c("name").is_in(NAMED)))
    print("\n## Top 20 under whole runs")
    print(fmt.head(20))
    for k in ("gap", "adj gap", "both"):
        print(f"\n## Top 12 under {k}")
        print(t.sort(k, descending=True).head(12).select("name", "runs", c(k).round(1), "rank whole"))


if __name__ == "__main__":
    main()
