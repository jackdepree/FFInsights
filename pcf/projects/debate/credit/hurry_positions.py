# ruff: noqa
# Needs debate/credit/tests/ (branch claude/debate-tests-bb9063).
"""Opus's check of I1522: do hurries only say who plays end and who plays inside? Ends and interior men apart.
Run from pcf/ with debate/credit/tests on disk: python projects/debate/credit/hurry_positions.py"""
import sys
import numpy as np, polars as pl
sys.path.insert(0,'projects/debate/credit/tests')
import inspect, hurries as H
c=pl.col
src=inspect.getsource(H.rates).replace('over("season", "group")','over("season", "sub")')
src=src.replace('x = x.drop_nulls("group").with_columns(','x = x.drop_nulls("group").with_columns(sub=pl.when(c("pos")=="DE").then(pl.lit("end")).when(c("pos").is_in(["DT","NT"])).then(pl.lit("inside")).otherwise("group")).with_columns(',1)
src=src.replace('x.select("pid", "season", "group",','x.select("pid", "season", "sub", "group",')
ns=dict(vars(H)); exec(src.replace('def rates','def rates2'),ns)
x0,_=H.rates(); x,_=ns['rates2']()
print(x['sub'].value_counts().sort('sub'))
def go(x,label,by):
    p=H.pairs_of(x if by is None else x.with_columns(group=c(by)))
    old=H.GROUPS; H.GROUPS=tuple(p['group'].unique().to_list()); run,sc=H.walk(p); s0,s1=run(p['y'].to_numpy()); H.GROUPS=old
    g=p['group'].to_numpy(); ids=p['pid'].to_numpy()
    for name,w in [('line+edge',~np.isin(g,['ilb'])),*[(k,g==k) for k in sorted(set(g))]]:
        m=sc&w; r=H.gain_of(s0[m],s1[m],ids[m]); print(f"{label:34}{name:10} {100*r['gain']:+.2f} ({100*r['lo']:+.2f} to {100*r['hi']:+.2f}) rows {r['rows']}")
go(x0,'as tested',None)
go(x,'centred by position, one line fit',None)
go(x,'ends and inside fit apart','sub')
