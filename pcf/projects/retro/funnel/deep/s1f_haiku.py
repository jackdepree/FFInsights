import sys
sys.path.insert(0,'deep')
import lib, polars as pl, numpy as np
c=pl.col
stage=sys.argv[1] if len(sys.argv)>1 else 'haiku'
wb=lib.walk('winners_base.py',stage); v=lib.walk('deep/x1_variants.py',stage); pn=lib.walk('deep/x6_plain.py',stage)
fr=lib.merged(stage,{'b':wb,'x':v,'p':pn})
allb=[x for x in fr.columns if x.startswith('b__')]
def run(label,base,extra):
    j=lib.evaluate(stage,fr,base,extra,label)
    print(f"{label:60s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
S=['p__t_ship','p__c_ship']
run('shipped as a column beside base',allb,S)
run('shipped as a column alone',[],S)
run('pd beside base + shipped col',allb+S,['x__t_pd_snap','x__c_pd_snap'])
run('shipped col beside base + pd',allb+['x__t_pd_snap','x__c_pd_snap'],S)
# relation between raw and shipped
d=lib.data(stage)
f=d['folds'].join(d['rows'].select(*lib.KEYS,'shipped_targets','shipped_carries','season','pos'),on=lib.KEYS).filter(c('fold')==2020).filter(c('season')>=2018)
print(f.select(pl.corr('raw_targets','shipped_targets'),pl.corr('raw_carries','shipped_carries')))
for p in ('RB','WR','TE'):
    x=f.filter(c('pos')==p).drop_nulls('shipped_carries')
    print(p, 'shipped vs raw: max abs diff of linear fit residual', end=' ')
    A=np.column_stack([x['raw_carries'],np.ones(x.height)]); b=np.linalg.lstsq(A,x['shipped_carries'].to_numpy(),rcond=None)[0]
    print(b, np.abs(A@b-x['shipped_carries'].to_numpy()).max())
