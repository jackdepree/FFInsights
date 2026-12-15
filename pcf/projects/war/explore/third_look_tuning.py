# ruff: noqa: E401, E402, E501, E702
"""WAR's third look: choosing the abilities' prior sd on odd/even weeks of 2022-2023 against a fitted no-player model.
Output: third_look_tuning.txt."""
from pcf.core.seal import seal; seal()
import sys,time; sys.path.insert(0,"projects/war/explore")
import latent as L, numpy as np
p,r=L.data()
D=L.Data(p,r,[2022,2023])
odd=(D.p["week"].to_numpy()%2==1)
Dtr, Dte = L.restrict(D, odd), L.restrict(D, ~odd)
L.TAU=0.4; mi=L.fitm(Dtr,iters=600)
L.UV_SD=3.0
m0=L.fitm(Dtr,iters=1500,init=mi,fix_L=True,no_players=True); b=L.nll(m0,Dte); print(f"no players: train loss {m0.loss(Dtr).item():,.1f}", flush=True)
for tau in (0.003, 0.01, 0.03):
    L.TAU=tau; t=time.time()
    m=L.fitm(Dtr,iters=1500,init=mi,fix_L=True); o=L.nll(m,Dte)
    it=sum(o[k]-b[k] for k in L.ITEMS)
    print(f"tau {tau}: ({time.time()-t:.0f}s) | held-out items {it:+.1f} | flag {o['flag']-b['flag']:+.1f} | " + " ".join(f"{k} {o[k]-b[k]:+.1f}" for k in L.ITEMS), flush=True)
