"""PLAN.md check 6: planted edges on N random lines of 2024, toward the over."""
import sys; S="C:/Users/jacka/Documents/GitHub/FFInsights/.claude/worktrees/loop-lap1-search-8186e5/pcf/projects/loop/lap1/scorer"; sys.path.insert(0,S)
import numpy as np, core
from concurrent.futures import ProcessPoolExecutor
def one(a):
    n,e,k=a; data=core.load_stage("search"); F0=core.frame(data); rng=np.random.default_rng(9000+k); N=len(F0["over"]); fl=np.zeros(N,bool); fl[rng.choice(N,n,replace=False)]=True
    over=F0["over"].copy(); lose=fl&(over==0); over[lose&(rng.random(N)<e/100/max(lose.sum()/n,1e-9))]=1
    F=dict(F0); F["over"]=over; F["p0"]=core.opponent(F["gw"],F["stat"],over); r=core.score(data,None,F=F,X=fl.astype(float)[:,None])
    return n,e,r["gain"][0]>0 and r["copies_beaten"]>15,r["gain"][0]
if __name__=="__main__":
    J=[(n,e,k) for n in(70,200,250,500,1000) for e in(0,5,10,20) for k in range(24)]
    with ProcessPoolExecutor(6) as ex: O=list(ex.map(one,J,chunksize=8))
    print("6. share of 24 plants passing the search bar on 2024 (edge in points of win rate)"); print("   lines    0      5      10     20   | mean gain at 20")
    for n in(70,200,250,500,1000): print(f"   {n:5d}"+"".join(f"{np.mean([o[2] for o in O if o[0]==n and o[1]==e]):7.0%}" for e in(0,5,10,20))+f"   | {np.mean([o[3] for o in O if o[0]==n and o[1]==20]):+.3f}%")
