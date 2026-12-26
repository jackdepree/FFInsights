# ruff: noqa: E501
"""Separate rebuild (polars) of the defenders' team part: odd weeks against even weeks."""

import polars as pl

c = pl.col
d = pl.read_parquet("C:/Users/jacka/AppData/Local/Temp/claude/s/363979214344/scratchpad/def.parquet").with_columns(h=c("game_id").str.slice(5, 2).cast(pl.Int32) % 2)
for job, gr in (("rush", "DL"), ("rush", "LB"), ("run", "DL"), ("run", "LB"), ("cover", "DB")):
    x = d.filter((c("job") == job) & (c("grp") == gr)).with_columns(e=c("sum") - c("size") * c("sum").sum().over("season") / c("size").sum().over("season"))
    k = ["season", "defteam", "pl"]
    g = x.group_by(*k, "h").agg(e=c("e").sum(), n=c("size").sum())
    g = g.with_columns(eo=c("e").sum().over("season", "defteam", "h") - c("e"), no=c("n").sum().over("season", "defteam", "h") - c("n"))
    a = g.join(g.with_columns(h=1 - c("h")), on=[*k, "h"], suffix="2").filter((c("n") + c("n2") >= 200) & (c("n") > 40) & (c("n2") > 40) & (c("no2") > 40))
    a = a.with_columns(w=c("n2") * c("no2") / (c("n2") + c("no2")), x=c("e") / c("n"), y=c("e2") / c("n2"), o=c("eo2") / c("no2"))
    z = c("w") * (c("x") - (c("w") * c("x")).sum() / c("w").sum())
    print("rebuild", job, gr, "%.2f" % a.select((z * c("o")).sum() / (z * c("y")).sum()).item())
