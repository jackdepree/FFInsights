import sys
sys.path.insert(0,'deep')
import lib, polars as pl
stage=sys.argv[1] if len(sys.argv)>1 else 'haiku'
wb=lib.walk('winners_base.py',stage); v=lib.walk('deep/x1_variants.py',stage)
fr=lib.merged(stage,{'b':wb,'x':v})
base=[x for x in fr.columns if x.startswith('b__')]
def cols(keys):
    out=[]
    for k in keys:
        out+= [f'x__t_{k}',f'x__c_{k}']
    return out
sets={'snap':['pd_snap'],'act':['pd_act'],'hat':['pd_hat'],'usual':['pd_usual'],'last':['pd_last'],'shr':['pd_shr'],
      'report4':['rep_rq','rep_rd','rep_pl','rep_pn'],
      'snap+usual':['pd_snap','pd_usual'],'snap+act+hat':['pd_snap','pd_act','pd_hat'],'report4+usual':['rep_rq','rep_rd','rep_pl','rep_pn','pd_usual']}
print(stage)
for name,ks in sets.items():
    for beside in (False,True):
        j=lib.evaluate(stage,fr,base if beside else [],cols(ks),f's1 {name} beside={beside}')
        g=lib.gain(j); gt=lib.gain(j,'targets'); gc=lib.gain(j,'carries')
        print(f"{name:14s} {'beside' if beside else 'alone ':6s} both {lib.fmt(g)} | t {gt[0]:+.2f} c {gc[0]:+.2f}")
