import sys
sys.path.insert(0,'deep')
import lib, polars as pl, numpy as np
c=pl.col
stage=sys.argv[1] if len(sys.argv)>1 else 'haiku'
wb=lib.walk('winners_base.py',stage); v=lib.walk('deep/x1_variants.py',stage); pn=lib.walk('deep/x6_plain.py',stage)
k=lib.walk('round2/r2-3_chg_room_kernel.py',stage); m=lib.walk('round2/r2-4_posmix_shrunk.py',stage)
print('walked',flush=True)
fr=lib.merged(stage,{'b':wb,'x':v,'p':pn,'k':k,'m':m})
allb=[x for x in fr.columns if x.startswith('b__')]
S=['p__t_ship','p__c_ship']; PD=['x__t_pd_snap','x__c_pd_snap']
K=['k__c_chg_room_kernel','k__t_chg_room_kernel']; M=['m__t_shr_mix']
def run(label,base,extra,tf=2016,btf=2016,bcols=None):
    j=lib.cross(stage,fr,base,extra,label,try_from=tf,base_from=btf,baseline_cols=bcols)
    print(f"{label:62s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
    return j
print(stage, k.columns, m.columns)
run('base fit from 2016 (vs shipped)',allb,[])
run('base fit from 2017 (vs the real shipped line)',allb,[],2017)
run('base+pd fit from 2016 (round two\'s)',allb,PD)
run('base+ship col from 2016',allb,S)
print('-- the two leads')
run('kernel beside base, 2016',allb,K)
run('kernel beside base+ship, 2016',allb+S,K)
run('kernel beside base, fit 2017 (baseline: base fit 2017)',allb,K,2017,2017,allb)
run('mix beside base, 2016',allb,M)
run('mix beside base+ship, 2016',allb+S,M)
run('mix beside base, fit 2017 (baseline: base fit 2017)',allb,M,2017,2017,allb)
