import sys; sys.path.insert(0,'projects/truth-data')
import numpy as np, stuff_rules as S, polars as pl
real=S.linear_sum_assignment
def nearest(cost):          # shortest pair first, each blocker takes the man nearest him
    cost=np.array(cost,float); near=cost.argmin(1); R=[];C=[]
    for i in np.argsort(cost.min(1)):
        j=near[i]
        if cost[i,j]<999 and j not in C: R.append(i);C.append(j)
    return np.array(R,int),np.array(C,int)
mix={"45/35/20":{"beaten":.45,"unblocked":.35,"bad hole":.2},"35/45/20":{"beaten":.35,"unblocked":.45,"bad hole":.2},"45(half old)/35/20":{"beaten":.225,"beaten long ago":.225,"unblocked":.35,"bad hole":.2}}
for lab,fn in (("as written",real),("each blocker his nearest man",nearest)):
    S.linear_sum_assignment=fn; print(lab); print(S.confusion(200).to_pandas().round(2).to_string() if False else S.confusion(200))
    for k,m in mix.items():
        g=S.mixture(m,1500); print("  ",k,{q:round(float(g[q].fill_null(False).mean()),2) for q in S.CAUSES})
