import sys
from pcf.core.seal import seal
seal()
sys.path.insert(0,'projects/expectation-audit/build')
import compare as C
import polars as pl
c=pl.col
raw=C.raw_targets()["yac"]
a=C.read("stab_old_next").filter(c("measure")=="yac_oe"); b=C.read("stab_s2_next").filter(c("measure")=="yac_oe")
k=["gsis_id","season"]
j=a.select(*k,"w",old=c(a["shipped"][0]),om=c("m1"),ox=c("x") if "x" in a.columns else c("m1")).join(b.select(*k,new=c(b["shipped"][0]),nm=c("m1"),nx=c("x")),on=k)
j=j.with_columns(c("season").cast(pl.Int64))
g=j.with_columns(season=c("season")+1).join(raw,on=k,how="left",maintain_order="left").with_columns(t=c("season")-1)
print(sorted(g["t"].unique()))
for lab,f in (("all",pl.lit(True)),("target<=2019",c("season")<=2019),("target>=2020",c("season")>=2020)):
    d=g.filter(f)
    for o,n in (("old","new"),("om","nm"),("ox","nx")):
        print(lab,o,C.corr_move(d["raw"].to_numpy(),d["w"].to_numpy(),d[o].to_numpy(),d[n].to_numpy(),d["gsis_id"].to_numpy(),500))
