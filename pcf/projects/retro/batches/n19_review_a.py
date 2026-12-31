"""N19 review check (the build chat), made after the result. Run: python <this> <folder of n19_common.py>, with PCF_DATA_DIR set and n19_players.py run first."""
# ruff: noqa
import sys; sys.path.insert(0,sys.argv[1])
import numpy as np, polars as pl, n19_common as N
c=pl.col; p=pl.read_parquet(N.OUT/"players.parquet"); call=N.callers()
print("seasons",p["season"].min(),p["season"].max(),p.height)
T=N.Teams(p); amb=T.p["amb"].to_numpy(); dev=T.dev(amb); side=T.cells["side"].to_numpy()
rng=np.random.default_rng(7)
# pooled with each side on equal footing
sd={s:dev[side==s].std() for s in("offense","defense")}
def stat(d): return np.mean([np.mean(d[side==s]**2)/sd[s]**2 for s in sd])
null=[stat(T.dev(amb,T.shuffled_cells(rng))) for _ in range(500)]
print("equal-footing pooled: beats",np.mean(stat(dev)>np.array(null)))
# within-team covariance by position pair
q=T.p.with_columns(e=c("amb")-c("amb").mean().over("season","pos"),w=c("snaps")/c("snaps").sum().over("team","season","side"))
g=q.group_by("team","season","side","pos").agg(x=(c("e")*c("w")).sum())
for s in sd:
    w=g.filter(c("side")==s).pivot(on="pos",index=["team","season"],values="x").fill_null(0)
    cols=w.columns[2:]; C=np.cov(w.select(cols).to_numpy().T)*1e4
    print(s,cols); print(np.round(np.corrcoef(w.select(cols).to_numpy().T),2)); print(" var sum",round(np.trace(C),2),"cov sum",round(C.sum()-np.trace(C),2))
    # same split for value-shuffled copies
    tr=[];co=[]
    base=q.filter(c("side")==s)
    keys=base.select(k=pl.concat_str(["season","pos"],separator="|"))["k"].to_numpy(); idx=[np.flatnonzero(keys==k) for k in np.unique(keys)]; ev=base["e"].to_numpy()
    for _ in range(60):
        x=ev.copy()
        for i in idx: x[i]=ev[i[rng.permutation(len(i))]]
        W=base.with_columns(e=pl.Series(x)).group_by("team","season","pos").agg(x=(c("e")*c("w")).sum()).pivot(on="pos",index=["team","season"],values="x").fill_null(0)
        D=np.cov(W.select(cols).to_numpy().T)*1e4; tr.append(np.trace(D)); co.append(D.sum()-np.trace(D))
    print(" shuffled: var sum",round(np.mean(tr),2),"cov sum",round(np.mean(co),2))
# offense repeat: difference, robustness, roster
pr=N.pairs(T,call,"caller").filter(c("side")=="offense")
roster=q.select("gsis_id","season","team","side","e","w")
prev=roster.select("gsis_id","side",season=c("season")+1,ep="e")
exp=roster.join(prev,on=["gsis_id","side","season"],how="left").with_columns(c("ep").fill_null(0)).group_by("team","season","side").agg(rx=(c("ep")*c("w")).sum(),back=c("w").filter(c("ep")!=0).sum())
cells=T.cells.join(exp,on=["team","season","side"],how="left",maintain_order="left"); rx=cells["rx"].to_numpy()
# returning teammates share
def go(pr,l):
    i,j,s,t=pr["i"].to_numpy(),pr["j"].to_numpy(),pr["same"].to_numpy(),pr["team"].to_numpy()
    f=lambda k:N.corr(dev[i][k&s],dev[j][k&s])-N.corr(dev[i][k&~s],dev[j][k&~s])
    al=np.ones(len(i),bool); u=np.unique(t); b=[]
    for _ in range(3000):
        ix=np.concatenate([np.flatnonzero(t==z) for z in rng.choice(u,len(u))]); a=ix[s[ix]]; d=ix[~s[ix]]
        b.append(N.corr(dev[i][a],dev[j][a])-N.corr(dev[i][d],dev[j][d]))
    def part(k):
        A=np.c_[np.ones(k.sum()),rx[j][k]]; r=lambda y:y-A@np.linalg.lstsq(A,y,rcond=None)[0]
        return N.corr(r(dev[i][k]),r(dev[j][k]))
    print(l,"same %.2f new %.2f diff %.2f (90%% %.2f to %.2f) | roster's own past r %.2f; with it out: same %.2f new %.2f"%(N.corr(dev[i][s],dev[j][s]),N.corr(dev[i][~s],dev[j][~s]),f(al),*np.nanpercentile(b,[5,95]),N.corr(rx[j],dev[j]),part(s),part(~s)))
go(pr,"offense"); go(pr.filter(~c("team").is_in(["SF","KC","BAL"])),"offense w/o SF KC BAL"); go(N.pairs(T,call,"caller").filter(c("side")=="defense"),"defense")
# offense spread without 2019, and without SF/KC/BAL
sea=T.cells["season"].to_numpy(); tm=T.cells["team"].to_numpy()
for l,k in(("offense w/o 2019",(side=="offense")&(sea!=2019)),("offense w/o 2019 MIN,SF",(side=="offense")&~((sea==2019)&np.isin(tm,["MIN","SF"])))):
    v=N.variance_test(T,amb,rng,copies=500,pick=k); print(l,"beats",v["beats"],"of 500")
