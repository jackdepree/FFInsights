import sys
sys.path.insert(0,'deep')
import lib, polars as pl
stage=sys.argv[1]
wb=lib.walk('winners_base.py',stage); pn=lib.walk('deep/x6_plain.py',stage)
k=lib.walk('round2/r2-3_chg_room_kernel.py',stage); m=lib.walk('round2/r2-4_posmix_shrunk.py',stage)
v1=lib.walk('deep/v1_kern_sameteam.py',stage); v2=lib.walk('deep/v2_pos16.py',stage)
fr=lib.merged(stage,{'b':wb,'p':pn,'k':k,'m':m,'v1':v1,'v2':v2})
allb=[x for x in fr.columns if x.startswith('b__')]; S=['p__t_ship','p__c_ship']
def run(label,extra,base=allb+S):
    j=lib.cross(stage,fr,base,extra,label,try_from=2016,base_from=2016,baseline_cols=base)
    print(f"{label:60s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
    return j
print(stage)
run('V1 same-team share beside base+ship',['v1__t_kern_same','v1__c_kern_same'])
run('V1 beside base+ship+kernel (does the kernel add more?)',['v1__t_kern_same','v1__c_kern_same'],allb+S+['k__c_chg_room_kernel','k__t_chg_room_kernel'])
run('V2 16-week mix beside base+ship',['v2__t_pos16'])
run('V2 beside base+ship+shrunk mix',['v2__t_pos16'],allb+S+['m__t_shr_mix'])
