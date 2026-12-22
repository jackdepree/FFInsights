import sys
sys.path.insert(0,'deep')
import lib, polars as pl
stage=sys.argv[1] if len(sys.argv)>1 else 'haiku'
wb=lib.walk('winners_base.py',stage); v=lib.walk('deep/x1_variants.py',stage); dd=lib.walk('deep/x3_depth.py',stage)
fr=lib.merged(stage,{'b':wb,'x':v,'d':dd})
allb=[x for x in fr.columns if x.startswith('b__')]
def run(label,base,extra):
    j=lib.evaluate(stage,fr,base,extra,label)
    print(f"{label:60s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
D=lambda *ks:[f'd__{p}_{k}' for k in ks for p in 'tc']
run('depth flags d1 d2 d3 beside base',allb,D('d1','d2','d3'))
run('depth 1/rank beside base',allb,D('dinv'))
run('depth flags + pd beside base',allb,D('d1','d2','d3')+['x__t_pd_snap','x__c_pd_snap'])
run('pd beside base + depth flags',allb+D('d1','d2','d3'),['x__t_pd_snap','x__c_pd_snap'])
