"""Which credited touches does WAR drop because the player isn't in that touch's group? (counts only)
Run from pcf/: python projects/debate/credit/dropped.py"""
import polars as pl

from pcf.experts.war import data as D
from pcf.experts.war import ratings as R

c = pl.col
f = D.frames(range(2021, 2025))
x = R.involvements(f.plays).rename({"grp": "touch"})
x = x.join(f.positions.rename({"gsis_id": "pid"}), on=["pid", "season"], how="left").with_columns(
    his=pl.coalesce("grp", "grp_any")
)
x = x.with_columns(slot=pl.when(c("touch").is_in(["WR", "TE"])).then(pl.lit("target")).otherwise("touch"))
x = x.unique(["game_id", "play_id", "pid", "slot"])
kept = (
    pl.when(c("slot") == "target").then(c("his").is_in(["WR", "TE"]))
    .when(c("slot") == "QB").then(c("his") == "QB").otherwise(c("his") == "RB")
)
t = x.with_columns(kept=kept).group_by("slot", "his").agg(
    n=pl.len(), kept=c("kept").first(), epa=c("epa").sum().round(0)
)
with pl.Config(tbl_rows=40):
    print(t.with_columns(share=(c("n") / c("n").sum().over("slot")).round(3)).sort("slot", "n", descending=True).filter(c("n") > 60))
b = x.filter((c("his") == "RB") & (c("slot") == "target")).group_by("pid", "season").agg(targets=pl.len(), epa=c("epa").sum())
r = x.filter((c("his") == "RB") & (c("slot") == "RB")).group_by("pid", "season").agg(runs=pl.len())
j = r.filter(c("runs") >= 100).join(b, on=["pid", "season"], how="left").fill_null(0)
s = c("targets") / (c("targets") + c("runs"))
print("backs with 100+ runs:", j.height, "season; targets as a share of his touches: median", j.select(s.median()).item(),
      "top tenth", j.select(s.quantile(0.9)).item(), "; points on targets, sd", j["epa"].std())
