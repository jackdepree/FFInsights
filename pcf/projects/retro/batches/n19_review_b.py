"""N19 review check (the build chat), made after the result. Run: python <this> <folder of n19_common.py>, with PCF_DATA_DIR set and n19_players.py run first."""
# ruff: noqa
import sys; sys.path.insert(0,sys.argv[1])
import numpy as np, polars as pl, n19_common as N
c=pl.col; p=pl.read_parquet(N.OUT/"players.parquet"); T=N.Teams(p); amb=T.p["amb"].to_numpy(); dev=T.dev(amb)
ce=T.cells.with_columns(dev=pl.Series(dev)); side=ce["side"].to_numpy(); sea=ce["season"].to_numpy(); tm=ce["team"].to_numpy()
rng=np.random.default_rng(11)
print(ce.filter(c("side")=="offense").sort("dev",descending=True).head(6))
bad=(side=="offense")&(sea==2019)&np.isin(tm,["MIN","SF"]); badi=np.flatnonzero(bad)
for l,ex in (("all",[]),("w/o 2019 MIN,SF",badi)):
    pr=N.pairs(T,N.callers()).filter(~c("i").is_in(list(map(int,ex)))&~c("j").is_in(list(map(int,ex))))
    for s in ("both","offense"):
        q=pr if s=="both" else pr.filter(c("side")=="offense"); r=N.repeat(dev,q,rng); print(l,s,{k:round(v,3) for k,v in r.items()}, "(b)",N.holds({"beats":0,"copies":1},r)[1])
# value-only shuffles, offense, all / without the two
def vals(pick,n=500):
    real=np.mean(dev[pick]**2); k=0
    for _ in range(n):
        x=amb.copy()
        for g in T.groups: x[g]=amb[g[rng.permutation(len(g))]]
        k+=real>np.mean(T.dev(x)[pick]**2)
    return k
o=side=="offense"; print("values only, offense of 500: all",vals(o),"w/o two",vals(o&~bad),"w/o 2019",vals(o&(sea!=2019)))
# both real and copies drop their two largest offense cells (fair trim)
def trim(d): return np.sort(d[o]**2)[:-2].mean()
print("trim two largest from real and every copy: beats",sum(trim(dev)>trim(T.dev(amb,T.shuffled_cells(rng))) for _ in range(500)),"of 500")
m=T.p.with_columns(cell=pl.Series(T.cell)).filter(c("cell").is_in(list(map(int,badi)))).sort("snaps",descending=True)
print(m.group_by("team","pos").agg(pl.len(),c("snaps").sum(),amb=(c("amb")*c("snaps")).sum()/c("snaps").sum()).sort("team","pos"))
