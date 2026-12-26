# ruff: noqa: E501
"""H339, a check added after the scored run: the QB's number constant within his team-season (no leave-one-out)."""

from rp_common import c, cluster_slope, interval, say
from rp_qbrun import fit, starters, table

t = table()
s = starters().group_by("qb", "season").agg(q=c("designed").mean())
u = t.join(s, on=["qb", "season"], how="left", maintain_order="left").with_columns(z=c("q"))
_, cl, _, rx, y = fit(u, "oe")
say(
    "  QB's own-season average, constant within the season, call held:",
    interval(*cluster_slope(rx, y, cl)),
)
one = t.group_by("posteam", "season").agg(k=c("qb").n_unique()).filter(c("k") > 1)
_, cl, _, rx, y = fit(
    t.join(one.select("posteam", "season"), on=["posteam", "season"], how="semi"), "oe"
)
say("  only team-seasons with two or more starting passers:", interval(*cluster_slope(rx, y, cl)))
