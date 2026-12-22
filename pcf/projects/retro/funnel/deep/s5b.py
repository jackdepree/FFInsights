import sys
sys.path.insert(0,'deep')
import lib, pieces, polars as pl
stage=sys.argv[1]
fr=pieces.frame(stage)
v3=lib.walk('deep/v3_t_act.py',stage)
fr=fr.join(v3.rename({'t_act':'v3__t_act'}),on=lib.KEYS,how='left',maintain_order='left')
four=pieces.cols(['pie','c_act','t_pos','ship'])
def run(label,base,extra):
    j=lib.evaluate(stage,fr,base,extra,label)
    print(f"{label:58s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
print(stage)
run('V3 t_act beside the four-piece',four,['v3__t_act'])
run('drop t_pie (keep c_pie) from four-piece: what t_pie adds',[x for x in four if x!='b__t_pie'],['b__t_pie'])
run('drop c_act: what c_act adds beside the rest',[x for x in four if x!='b__c_act'],['b__c_act'])
