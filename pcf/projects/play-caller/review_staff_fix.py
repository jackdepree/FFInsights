"""Review check: I892 with Miami 2022 corrected to Josh Boyer (the staff table says Vic Fangio)."""
# ruff: noqa
import sys,numpy as np
from pathlib import Path
from pcf.experts.play_caller import blitz as B, ladder as L
from pcf.experts.play_caller.run import load
for fix in (0,1):
    t=load(Path(sys.argv[1]))["tables"]["def"]
    if fix:
        for x in t.seasons:
            if (x["team"],x["season"])==("MIA",2022): x["coord"]="josh boyer"
    r=B.table_rows(t); w=B.walk(r,range(2019,2025))
    for b in("team","hc"):
        print("fixed" if fix else "as run",b,[tuple(round(float(v),2) for v in L.gain_interval(w["dc"],w[b],w["club"],4000,sd)) for sd in (0,1)])
    if fix:
        rng=np.random.default_rng(892); g=[]
        for _ in range(19):
            c=r["dc"].copy()
            for s in np.unique(r["season"]):
                k=np.flatnonzero(r["season"]==s); c[k]=r["dc"][rng.permutation(k)]
            v=B.walk({**r,"dc":c},range(2019,2025)); g.append(L.gain_interval(v["dc"],v["team"],v["club"],50)[0])
        print("best shuffled",round(max(g),2))
