import sys
sys.path.insert(0,'deep')
import lib, polars as pl
stage=sys.argv[1] if len(sys.argv)>1 else 'haiku'
wb=lib.walk('winners_base.py',stage); v=lib.walk('deep/x1_variants.py',stage); sh=lib.walk('deep/x5_shape.py',stage)
fr=lib.merged(stage,{'b':wb,'x':v,'s':sh})
allb=[x for x in fr.columns if x.startswith('b__')]
def run(label,base,extra):
    j=lib.evaluate(stage,fr,base,extra,label)
    print(f"{label:60s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
S=lambda *ks:[f's__{p}_{k}' for k in ks for p in 'tc']
run('shipped squared',allb,S('sq'))
run('shipped sqrt',allb,S('rt'))
run('shipped x big flag',allb,S('big'))
run('NULL: shipped x hash split (h0,h1)',allb,S('h0','h1'))
run('pd beside base + sq',allb+S('sq'),['x__t_pd_snap','x__c_pd_snap'])
run('sq beside base + pd',allb+['x__t_pd_snap','x__c_pd_snap'],S('sq'))
