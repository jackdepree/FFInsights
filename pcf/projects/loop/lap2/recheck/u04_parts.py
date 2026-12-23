import sys
from pathlib import Path
S=Path(sys.argv[1]); sys.path.insert(0,str(S/"scorer")); sys.path.insert(0,str(S/"tries"))
import paths, core
import numpy as np, polars as pl
c=pl.col; K=core.KEYS
def ev(data,vals,base):
    P=core.panel(data,vals); r=core.walk(data,P,P["X"]); n=core.rows_scored(data,P,r["pred"]); return n,r["coef"]
def g(b,n,m):
    d=(b["rs"]-n["rs"]).to_numpy()[m]; x=b["rs"].to_numpy()[m]; q=core.resample(d,x,b["game_id"].to_numpy().astype(str)[m]); return f"{q[0]:+.3f}% ({q[1]:+.3f} to {q[2]:+.3f}) n={m.sum()}"
# reproduce logged results without copies
for st in ("search","gate"):
    data=core.load_stage(st)
    tries={}
    for t in ("u04_young_pedigree","u07_limited_practice"):
        v,_,_=core._call(S/"tries"/f"{t}.py",data,None); tries[t]=v.drop("gw")
    P0=core.panel(data,tries["u04_young_pedigree"]); base=core.rows_scored(data,P0,core.walk(data,P0,None)["pred"])
    al=np.ones(base.height,bool)
    for t,v in tries.items():
        n,_=ev(data,v,base); print(st,t,g(base,n,al),flush=True)
        if t.startswith("u04"): n4=n
    if st=="gate": continue
    r=data["cache"].get("roster"); r=pl.read_parquet(data["dir"]/"roster.parquet") if r is None else r
    r=r.sort("gsis_id","gw","game_id").with_columns(c("draft_number","rookie_year").forward_fill().over("gsis_id")).unique(["gsis_id","game_id"],keep="last")
    j=data["rows"].select(*K,"season","week").join(r.select(*K,"rookie_year","draft_number"),on=K,how="left").with_columns(e=c("season")-c("rookie_year").cast(pl.Int64,strict=False),p=(262.0/c("draft_number").cast(pl.Float64,strict=False)).log().fill_null(0))
    def col(x): return j.select(*K,z=x.cast(pl.Float64).fill_null(0))
    e,p=c("e"),c("p")
    V={"rookies only, pick":pl.when(e==0).then(p).otherwise(0),"2nd year only, pick":pl.when(e==1).then(p).otherwise(0),"3rd-4th year only, pick":pl.when(e.is_between(2,3)).then(p).otherwise(0),"young flag, no pick":e.is_between(0,1),"pick, everyone":p}
    info=base.select(K).join(j.select(*K,"e","p","week"),on=K,how="left",maintain_order="left"); ee=info["e"].fill_null(99).to_numpy(); wk=info["week"].to_numpy(); pk=info["p"].to_numpy()
    print("u04 on rookies",g(base,n4,ee==0)); print("u04 on 2nd year",g(base,n4,ee==1)); print("u04 on others",g(base,n4,ee>1))
    y=(ee<=1)
    print("u04 young wk1-4",g(base,n4,y&(wk<=4))); print("u04 young wk5-9",g(base,n4,y&(wk>4)&(wk<=9))); print("u04 young wk10+",g(base,n4,y&(wk>=10)))
    d=(base["y"]-base["mean"]).to_numpy()
    for nm,m in (("rookie top 64",(ee==0)&(pk>=np.log(262/64))),("rookie later/undrafted",(ee==0)&(pk<np.log(262/64))),("2nd yr top 64",(ee==1)&(pk>=np.log(262/64))),("2nd yr later",(ee==1)&(pk<np.log(262/64))),("vets",ee>1)): print("actual minus forecast, yards:",nm,round(d[m].mean(),2),"n",m.sum())
    for k,x in V.items():
        n,cf=ev(data,col(x),base); print("ALT",k,g(base,n,al),{s:round(q["z"],2) for s,q in cf.items()},flush=True)
