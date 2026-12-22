import sys
sys.path.insert(0,'deep')
import lib, polars as pl, numpy as np
c=pl.col
stage=sys.argv[1] if len(sys.argv)>1 else 'haiku'
wb=lib.walk('winners_base.py',stage); v=lib.walk('deep/x1_variants.py',stage); pn=lib.walk('deep/x6_plain.py',stage); hs=lib.walk('deep/x7_has.py',stage)
fr=lib.merged(stage,{'b':wb,'x':v,'p':pn,'h':hs})
allb=[x for x in fr.columns if x.startswith('b__')]
def run(label,base,extra):
    j=lib.evaluate(stage,fr,base,extra,label)
    print(f"{label:60s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
H=['h__t_has','h__c_has']
run('has-shipped flag beside base',allb,H)
run('has flag + team fc x flag beside base',allb,H+['h__t_hasfc','h__c_hasfc'])
run('shipped col beside base + has flag',allb+H,['p__t_ship','p__c_ship'])
run('pd beside base + has flag',allb+H,['x__t_pd_snap','x__c_pd_snap'])
