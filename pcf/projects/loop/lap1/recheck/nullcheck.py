"""Do the rare-event tries hold any information, and what does the scorer do with it? (search stage, nothing logged)"""
import sys; B="C:/Users/jacka/Documents/GitHub/FFInsights/.claude/worktrees/loop-lap1-search-8186e5/pcf/projects/loop/lap1/"; sys.path.insert(0,B+"scorer")
import numpy as np, core, glob, tempfile, shutil
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
def one(t):
    st,name=t; data=core.load_stage(st); F=core.frame(data); f=Path(glob.glob(B+f"tries/{name}_*.py")[0]); tmp=Path(tempfile.mkdtemp()); (tmp/"d").mkdir()
    for x in("lines.parquet","history.parquet"): shutil.copyfile(data["dir"]/x,tmp/"d"/x)
    o=core.walk(f,tmp/"d",tmp/"o.parquet",data["last_gw"]).drop("gw"); X=core.information(F,o); cols=core.columns_of(o); y,p0=F["over"],F["p0"]; shutil.rmtree(tmp)
    r=core.score(data,None,F=F,X=X); s=[]
    for i,cn in enumerate(cols):
        v=np.nan_to_num(X[:,i]); m=v!=0; s.append(f"{cn}: {m.sum()} lines nonzero, overs {100*y[m].mean() if m.any() else float('nan'):.1f}% there, {100*y[~m].mean() if (~m).any() else float('nan'):.1f}% elsewhere")
    return f"{st} {name}: gain {r['gain'][0]:+.3f}% ({r['gain'][1]:+.3f} to {r['gain'][2]:+.3f}), {r['copies_beaten']}/19 | "+"; ".join(s)
if __name__=="__main__":
    with ProcessPoolExecutor(6) as ex:
        for l in ex.map(one,[("search",t) for t in("t02","t05","t12","t14","t15","t16","t17","t18","t22","t26")]+[("gate",t) for t in("t22","t26")]): print(l)
