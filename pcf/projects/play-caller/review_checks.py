"""Review check (the build chat, 2026-12-31, after the score): is the blitz card gain the man, or
just dropping last season when the coordinator is new? Run from pcf/ with the build folder."""
# ruff: noqa
import numpy as np
from pathlib import Path
import sys
from pcf.experts.play_caller import blitz as B, data as D, ladder as L
from pcf.experts.play_caller.run import load
t=load(Path(sys.argv[1]))["tables"]["def"]; r=B.table_rows(t)
ch=r["changed"].astype(float); known=r["dc"]!=0
r["own_new"]=r["own"]*ch; r["own_old"]=r["own"]*(1-ch); r["dc_new"]=r["dc"]*ch; r["dc_old"]=r["dc"]*(1-ch); r["none"]=r["own"]*0
# trust last season by whether the dc coached this team last year AND is seen
C={"avg":["none"],"team":["own"],"split":["own_old","own_new"],"dc":["own","dc"],"dc_only":["dc"],"split+dc":["own_old","own_new","dc"],"split+dc_new":["own_old","own_new","dc_new"],"split+dc_old":["own_old","own_new","dc_old"],"hc":["own","hc"]}
e={k:[] for k in C}; ix=[]
for s in range(2019,2025):
    a,b=r["season"]<s,r["season"]==s; ix.append(np.flatnonzero(b))
    for k,cs in C.items():
        X=np.column_stack([r[x][a] for x in cs]); w=np.linalg.lstsq(X,r["z"][a],rcond=None)[0] if k!="avg" else np.zeros(1)
        w=np.clip(w,0,2) if len(cs)==1 else L.solve(X,r["z"][a],np.zeros(len(cs)),np.full(len(cs),L.W_MAX))
        e[k].append((r["z"][b]-np.column_stack([r[x][b] for x in cs])@w)**2)
        if s==2024: print(k,dict(zip(cs,np.round(w,2))))
i=np.concatenate(ix); e={k:np.concatenate(v) for k,v in e.items()}; cl=r["team"][i]; c=r["changed"][i].astype(bool); kn=known[i]
al=np.ones(len(i),bool)
G={"all":al,"same dc":~c,"new dc":c,"new, has history":c&kn,"new, none":c&~kn}
print("mse",{g:{k:round(float(v[m].mean()),3) for k,v in e.items()} for g,m in G.items()})
for u,v in (("dc","team"),("split","team"),("dc","split"),("split+dc","split"),("split+dc_new","split"),("split+dc_old","split"),("team","avg"),("dc","avg"),("dc","hc"),("avg","team"),("dc_only","avg"),("dc","avg")):
    print(f"{u} over {v}: "+"; ".join(f"{g} n{m.sum()} {x[0]:+.0f}% ({x[1]:+.0f} to {x[2]:+.0f})" for g,m in G.items() for x in [L.gain_interval(e[u][m],e[v][m],cl[m])]))
q=lambda m,x:round(float(np.corrcoef(r[x][m],r["z"][m])[0,1]),2)
print("all rows 2017-24: corr with next z; same dc own",q(ch==0,"own"),"dc",q(ch==0,"dc"),"| new dc own",q(ch==1,"own"),"| new w/ history n",int(((ch==1)&known).sum()),"own",q((ch==1)&known,"own"),"dc",q((ch==1)&known,"dc"))
