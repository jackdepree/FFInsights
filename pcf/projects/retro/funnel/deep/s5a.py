import sys
sys.path.insert(0,'deep')
import lib, pieces, polars as pl
stage=sys.argv[1]
fr=pieces.frame(stage)
v5=lib.walk('deep/v5_fill2016.py',stage)
fr=fr.join(v5.rename({x:'v5__'+x for x in v5.columns if x not in lib.KEYS}),on=lib.KEYS,how='left',maintain_order='left')
V5=['v5__t_pie','v5__c_pie','v5__c_act','v5__t_pos']
four=pieces.cols(['pie','c_act','t_pos','ship'])
def run(label,base,extra):
    j=lib.evaluate(stage,fr,base,extra,label)
    print(f"{label:58s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
print(stage)
run('V5 (filled pies, no ship col) vs shipped',[],V5)
run('four-piece (pie,c_act,t_pos,ship) vs shipped',[],four)
run('V5 + ship col vs shipped',[],V5+pieces.PIECES['ship'])
run('ship col beside V5',V5,pieces.PIECES['ship'])
