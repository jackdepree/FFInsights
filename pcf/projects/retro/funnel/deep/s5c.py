import sys
sys.path.insert(0,'deep')
import lib, pieces, polars as pl
stage=sys.argv[1]
fr=pieces.frame(stage)
v=lib.walk('deep/v5b_fill2016_small.py',stage)
fr=fr.join(v.rename({x:'v5b__'+x for x in v.columns if x not in lib.KEYS}),on=lib.KEYS,how='left',maintain_order='left')
V=['v5b__c_pie','v5b__t_pos']
c1=pieces.cols(['c_pie','t_pos','ship'])
def run(label,base,extra):
    j=lib.evaluate(stage,fr,base,extra,label)
    print(f"{label:58s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
    return j
print(stage)
run('5b (filled c_pie, t_pos) vs shipped',[],V)
run('C1 (c_pie, t_pos, ship) vs shipped',[],c1)
run('C1 beside 5b (what C1 has more)',V,c1)
