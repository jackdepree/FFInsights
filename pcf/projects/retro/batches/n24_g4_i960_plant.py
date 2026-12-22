"""N24 group 4, I960, ADDED AFTER THE RESULT: the planted mover effect on the recreation itself (seed 0).
Run from pcf/: PYTHONPATH=src <venv python> projects/retro/batches/n24_g4_i960_plant.py
"""
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.argv = sys.argv[:1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n24_g4_i960 as m
p=m.fl.plays(); on=m.fl.on_field(p)
team_of=on.group_by("gsis_id","season").agg(team=pl.col("team").mode().first())
ev=m.fl.per_snap(m.recreation_seeded(0,on),"exp_voe").rename({"v":"ev"})
base=m.table(ev,"ev",team_of)
draws=[m.table(ev,"ev",team_of,plant_moved=0.5,rng=np.random.default_rng(i)) for i in range(200)]
out=["ADDED AFTER THE RESULT: the plant on the recreation itself (seed 0): movers' second season mixed half with noise, so moved r should fall to about 0.71 of itself (mean of 200 draws)"]
for g in ("ALL",*m.GROUPS):
    mr=np.mean([d[g]["r_move"] for d in draws]); gp=np.mean([d[g]["gap"] for d in draws])
    out.append(f"  {g}: moved r {base[g]['r_move']:+.2f} -> {mr:+.2f} (expected {0.707*base[g]['r_move']:+.2f}); gap {base[g]['gap']:+.2f} -> {gp:+.2f}")
print("\n".join(out))
open(Path(__file__).with_suffix('.txt'),'w',encoding='utf-8').write("\n".join(out)+"\n")
