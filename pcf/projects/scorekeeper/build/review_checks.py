"""Review check (the build chat, 2026-12-31, after the score): each strong column cleaned against the CEO rule
(road games x3), by span, season and team. Reads only. Run from pcf/ with PCF_DATA_DIR set."""
# ruff: noqa
import json, numpy as np, polars as pl
from pathlib import Path
from pcf.core.seal import seal
from pcf.experts.scorekeeper import crew, data, score
from pcf.experts.scorekeeper.columns import STRONG
seal(); c=pl.col
cells=data.cells(); print("last season read",cells["season"].max())
eff=crew.walk(cells,STRONG,list(range(2009,data.LAST+1)),rungs=(3,)); F={};V={}
for n in STRONG:
    f=score.frame(cells,n); a=score.cleaned(f,score.effect_matrix(f,eff,3)); F[n]=f; V[n]={"plain":f.plain,"road3":f.road3,"c3":a["clean"]}
P=[("c3","plain"),("c3","road3"),("road3","plain")]; old=json.load(open("projects/scorekeeper/build/results/results.json"))
sp={"held":score.HELD,"early":score.EARLY,"all":score.EARLY+score.HELD}
for s,ss in sp.items():
    r=score.compare([F[n] for n in STRONG],[V[n] for n in STRONG],P,ss)
    d=max(abs(r["columns"][n]["r"][k]-old[f"{s}/strong"]["columns"][n]["r"][k]) for n in STRONG for k in("plain","road3","c3")); print(s,"rerun max diff",d)
    for n in STRONG: print(" ",n,"; ".join(f"{a}-{b} {x[0]:+.3f} [{x[1]:+.3f},{x[2]:+.3f}]" for a,b in P for x in [r["columns"][n][f"{a}-{b}"]]))
for n in("run_end","pass_middle"):
    print(n,"c3-plain by season"," ".join(f"{x['target_season']}:{x['gain']:+.2f}" for x in score.per_season(F[n],V[n],"c3","plain")))
    for y in score.HELD:
        r=score.compare([F[n]],[V[n]],P[:2],tuple(k for k in score.HELD if k!=y))["columns"][n]; print("  held w/o",y,[tuple(round(v,3) for v in r[k]) for k in("c3-plain","c3-road3")])
    f=F[n]; ts=f.keys["target_season"].to_numpy(); tm=f.keys["team"].to_numpy(); m=np.isin(ts,score.HELD); g=[]
    for t in np.unique(tm):
        k=m&(tm!=t); s=ts[k]; y=score.demean(f.target[k],s); R=lambda x:np.corrcoef(score.demean(x[k],s),y)[0,1]; g.append((round(R(V[n]["c3"])-R(V[n]["plain"]),3),t))
    print("  leave one team out: lowest",sorted(g)[:3],"highest",sorted(g)[-2:])
# biggest leans now
e=eff.filter(c("season")==data.LAST)
st=cells.filter(c("season")==data.LAST).select("stadium_id","home_team").unique()
for n in STRONG:
    x=e.filter(c("column")==n).join(st,on="stadium_id").sort("e"); print(n,"2024 leans low",[(a,round(100*b,1)) for a,b in x.select("home_team","e").head(3).iter_rows()],"high",[(a,round(100*b,1)) for a,b in x.select("home_team","e").tail(3).iter_rows()])
