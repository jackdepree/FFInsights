import sys
sys.path.insert(0,'deep')
import lib, polars as pl, numpy as np
c=pl.col
stage=sys.argv[1] if len(sys.argv)>1 else 'haiku'
wb=lib.walk('winners_base.py',stage); v=lib.walk('deep/x1_variants.py',stage); pn=lib.walk('deep/x6_plain.py',stage)
fr=lib.merged(stage,{'b':wb,'x':v,'p':pn})
allb=[x for x in fr.columns if x.startswith('b__')]
def run(label,base,extra,tf):
    j=lib.evaluate(stage,fr,base,extra,label,train_from=tf)
    print(f"{label:46s} train from {tf}: both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
for tf in (2016,2017,2018):
    run('shipped col beside base',allb,['p__t_ship','p__c_ship'],tf)
    run('pd beside base',allb,['x__t_pd_snap','x__c_pd_snap'],tf)
    run('base vs shipped line',[],allb,tf)
