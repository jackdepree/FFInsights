"""Review check (2026-12-31): how firm the I892 intervals are, by number of resamples. Run from pcf/ with the build folder."""
# ruff: noqa
import sys,numpy as np
from pathlib import Path
from pcf.experts.play_caller import blitz as B, ladder as L
from pcf.experts.play_caller.run import load
t=load(Path(sys.argv[1]))["tables"]["def"]; r=B.table_rows(t); w=B.walk(r,range(2019,2025))
for b in("team","hc"):
    print(b,"100k draws x3 seeds",[tuple(round(float(v),2) for v in L.gain_interval(w["dc"],w[b],w["club"],100000,s)) for s in(0,1,2)])
    x=[float(L.gain_interval(w["dc"],w[b],w["club"],2000,s)[1]) for s in range(40)]; print("  2,000-draw lower ends: min %.2f median %.2f max %.2f, above 0 in %d of 40"%(min(x),np.median(x),max(x),sum(v>0 for v in x)))
