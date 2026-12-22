import sys
sys.path.insert(0,'deep')
import lib, polars as pl, numpy as np
stage='sonnet'
wb=lib.walk('winners_base.py',stage); v=lib.walk('deep/x1_variants.py',stage); pn=lib.walk('deep/x6_plain.py',stage)
k=lib.walk('round2/r2-3_chg_room_kernel.py',stage); m=lib.walk('round2/r2-4_posmix_shrunk.py',stage)
fr=lib.merged(stage,{'b':wb,'x':v,'p':pn,'k':k,'m':m})
allb=[x for x in fr.columns if x.startswith('b__')]
S=['p__t_ship','p__c_ship']; PD=['x__t_pd_snap','x__c_pd_snap']
K=['k__c_chg_room_kernel','k__t_chg_room_kernel']; M=['m__t_shr_mix']
def run(label,base,extra,tf=2016,btf=2016,bcols=None,level=0.90):
    j=lib.cross(stage,fr,base,extra,label,try_from=tf,base_from=btf,baseline_cols=bcols)
    print(f"{label:62s} both {lib.fmt(lib.gain(j,level=level))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
    return j
which=sys.argv[1]
if which=='a':
    run('S1 base fit from 2017, vs the real shipped line',allb,[],2017)
    run('S2 base+ship col fit 2016, vs shipped',allb,S)
    run('S3 ship col beside base (baseline: base)',allb,S,2016,2016,allb)
    run('S4 pd alone vs shipped',[],PD)
    run('S5 pd beside base+ship col',allb+S,PD,2016,2016,allb+S)
if which=='b':
    run('S6 pd_act beside base',allb,['x__t_pd_act','x__c_pd_act'],2016,2016,allb)
    run('S7 pd_hat beside base',allb,['x__t_pd_hat','x__c_pd_hat'],2016,2016,allb)
    run('S8 pd_usual beside base',allb,['x__t_pd_usual','x__c_pd_usual'],2016,2016,allb)
    run('S9 report flags beside base',allb,[f'x__{p}_rep_{q}' for q in ('rq','rd','pl','pn') for p in 'tc'],2016,2016,allb)
    run('S10 pd beside base fit 2017 (baseline base fit 2017)',allb,PD,2017,2017,allb)
if which=='c':
    run('S11 kernel beside base+ship col',allb+S,K,2016,2016,allb+S)
    run('S12 mix beside base+ship col',allb+S,M,2016,2016,allb+S)
    run('S13 kernel beside base fit 2017 (baseline base fit 2017)',allb,K,2017,2017,allb)
    run('S14 mix beside base fit 2017 (baseline base fit 2017)',allb,M,2017,2017,allb)
