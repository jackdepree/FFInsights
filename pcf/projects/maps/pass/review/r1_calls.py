"""Strategy chat's recheck of H313's blitz-against-a-deep-throw, on seasons the tests never used (2016-2021)."""
import common as K, numpy as np, polars as pl
from common import c, say
d=K.dropbacks(range(2016,2025)).filter(c("thrown"),c("air_yards").is_not_null(),c("rushers").is_not_null())
d=d.with_columns((c("rushers")>=5).cast(float).alias("bl"),(c("air_yards")>=15).cast(float).alias("deep"),
  pl.concat_str([c("season"),c("down"),c("ydstogo").cut([2,6,10]).cast(pl.String),c("yardline_100").cut([10,20,50,80]).cast(pl.String)],separator="|").alias("cell"),
  c("epa").clip(-6,6))
def dd(e,b,p,cell):
    # inside a situation: blitz gap on deep throws less blitz gap on others, weighted by the scarcest count
    n=cell.max()+1; k=cell*4+(2*b+p).astype(int); N=np.bincount(k,minlength=4*n).reshape(n,4); S=np.bincount(k,e,4*n).reshape(n,4)
    ok=N.min(1)>0; M=S[ok]/N[ok]; w=1/(1/N[ok]).sum(1); return float((w*((M[:,3]-M[:,2])-(M[:,1]-M[:,0]))).sum()/w.sum())
rng=np.random.default_rng(1)
def run(x,tag,edge=None):
    e,b,p=(x[k].to_numpy().astype(float) for k in("epa","bl","deep")); cell=K.codes(x["cell"])
    real=dd(e,b,p,cell); g=K.codes(x["game_id"]); o=np.argsort(g,kind="stable"); rows=np.split(o,np.flatnonzero(np.diff(g[o]))+1); bs=[]
    for _ in range(200):
        t=np.concatenate([rows[i] for i in rng.integers(0,len(rows),len(rows))]); bs.append(dd(e[t],b[t],p[t],cell[t]))
    def sh():
        q=np.lexsort((rng.random(len(b)),cell)); z=np.empty_like(b); z[np.argsort(cell,kind="stable")]=b[q]; return z
    nul=[dd(e,sh(),p,cell) for _ in range(19)]; z=sh(); pl_=dd(e-0.15*z*p,z,p,cell)-dd(e,z,p,cell)
    say(f"{tag:<34}{x.height:>7} throws, deep under blitz {int((b*p).sum()):>5}: {real:+.3f} [{np.percentile(bs,5):+.3f}, {np.percentile(bs,95):+.3f}] copies {min(nul):+.3f}..{max(nul):+.3f}; planted -0.15 -> {pl_:+.3f}")
run(d.filter(c("season")>=2022),"2022-24 (the tests' seasons)"); run(d.filter(c("season")<=2021),"2016-21 (fresh)")
for s in range(2016,2025): run(d.filter(c("season")==s),str(s))
f=d.filter(c("season")<=2021)
for k,lab in((0,"kept clean"),(1,"pressured")): run(f.filter(c("pressure")==k),f"2016-21, {lab}")
for lo,hi in((-99,0),(0,8),(8,15),(15,25),(25,99)):
    x=f.filter(c("air_yards")>=lo,c("air_yards")<hi); say(f"  depth {lo}..{hi}: blitz {x.filter(c('bl')==1)['epa'].mean():+.3f}, none {x.filter(c('bl')==0)['epa'].mean():+.3f}")
