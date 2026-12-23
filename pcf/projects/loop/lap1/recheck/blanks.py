"""For every try: how much of each column is blank, and does blank against filled carry the information? (search stage, nothing logged)"""
import sys; B="C:/Users/jacka/Documents/GitHub/FFInsights/.claude/worktrees/loop-lap1-search-8186e5/pcf/projects/loop/lap1/"; sys.path.insert(0,B+"scorer")
import numpy as np, core, glob, tempfile, shutil
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
def one(f):
    f=Path(f); data=core.load_stage("search"); F=core.frame(data); tmp=Path(tempfile.mkdtemp()); (tmp/"d").mkdir()
    for x in("lines.parquet","history.parquet"): shutil.copyfile(data["dir"]/x,tmp/"d"/x)
    o=core.walk(f,tmp/"d",tmp/"o.parquet",data["last_gw"]).drop("gw"); X=core.information(F,o); shutil.rmtree(tmp); r=[]
    for i,cn in enumerate(core.columns_of(o)):
        v=X[:,i]; b=np.isnan(v); g=v[~b]; top=max(np.unique(g,return_counts=True)[1])/len(g) if len(g) else 1
        r.append(f"{cn}: blank {b.mean():.0%}, commonest filled value {top:.0%}"+("  <-- CHECK" if b.mean()>.3 and top>.8 else ""))
    return f.stem+" | "+"; ".join(r)
if __name__=="__main__":
    with ProcessPoolExecutor(6) as ex:
        for l in ex.map(one,sorted(glob.glob(B+"tries/t[0-9]*.py"))): print(l)
