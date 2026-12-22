import sys
sys.path.insert(0,'deep')
import lib, polars as pl
stage=sys.argv[1] if len(sys.argv)>1 else 'haiku'
wb=lib.walk('winners_base.py',stage); v=lib.walk('deep/x1_variants.py',stage); dd=lib.walk('deep/x3_depth.py',stage); nn=lib.walk('deep/x4_depth_nop.py',stage)
fr=lib.merged(stage,{'b':wb,'x':v,'d':dd,'n':nn})
allb=[x for x in fr.columns if x.startswith('b__')]
def run(label,base,extra):
    j=lib.evaluate(stage,fr,base,extra,label)
    print(f"{label:60s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
N=lambda *ks:[f'n__{p}_{k}' for k in ks for p in 'tc']
run('rank by usual snap share, no p (a1 a2 a3)',allb,N('a1','a2','a3'))
run('rank by shipped forecast itself (b1 b2 b3)',allb,N('b1','b2','b3'))
run('pd beside base + a-flags',allb+N('a1','a2','a3'),['x__t_pd_snap','x__c_pd_snap'])
run('pd beside base + b-flags',allb+N('b1','b2','b3'),['x__t_pd_snap','x__c_pd_snap'])
run('depth (p-gated) beside base + a-flags',allb+N('a1','a2','a3'),[f'd__{p}_{k}' for k in ('d1','d2','d3') for p in 'tc'])
for y,pos in (('carries','RB'),('targets','WR'),('targets','TE'),('targets','RB')):
    r=lib.coefs(stage,fr,allb,[f'd__{y[0]}_{k}' for k in ('d1','d2','d3')],2020,y,pos)
    print(y,pos,{k:round(v[0],3) for k,v in r.items() if k.startswith('d__') or k=='raw'})
