import sys
sys.path.insert(0,'deep')
import lib, polars as pl
stage=sys.argv[1] if len(sys.argv)>1 else 'haiku'
wb=lib.walk('winners_base.py',stage); v=lib.walk('deep/x1_variants.py',stage); g=lib.walk('deep/x2_given_play.py',stage)
fr=lib.merged(stage,{'b':wb,'x':v,'g':g})
B=lambda *ks:[f'b__{k}' for k in ks]
allb=[x for x in fr.columns if x.startswith('b__')]
pd=['x__t_pd_snap','x__c_pd_snap']
def run(label,base,extra):
    j=lib.evaluate(stage,fr,base,extra,label)
    print(f"{label:60s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
    return j
print(stage)
run('pd beside plain pie only',B('t_pie','c_pie'),pd)
run('pd beside pie + c_act',B('t_pie','c_pie','c_act'),pd)
run('pd beside c_act only',B('c_act'),pd)
run('pd beside everything but c_act',[x for x in allb if x!='b__c_act'],pd)
run('pd beside all',allb,pd)
print('-- the given-play pies')
run('given-play pies (3) beside plain pie',B('t_pie','c_pie'),['g__t_pie_g','g__c_pie_g','g__c_act_g'])
run('given-play pies beside whole base',allb,['g__t_pie_g','g__c_pie_g','g__c_act_g'])
run('c_act_g beside whole base',allb,['g__c_act_g'])
run('pd beside base + given-play pies',allb+['g__t_pie_g','g__c_pie_g','g__c_act_g'],pd)
base_g=[x for x in allb if x not in ('b__t_pie','b__c_pie','b__c_act')]+['g__t_pie_g','g__c_pie_g','g__c_act_g']
run('base with pies swapped for given-play ones vs shipped',[],base_g)
run('  ...+ pd beside it',base_g,pd)
run('whole base vs shipped',[],allb)
run('whole base + pd vs shipped',[],allb+pd)
