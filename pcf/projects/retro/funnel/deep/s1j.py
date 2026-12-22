import sys
sys.path.insert(0,'deep')
import lib, pieces, polars as pl
stage=sys.argv[1]
fr=pieces.frame(stage)
for nm,f in (('x8','deep/x8_pies.py'),('g','deep/x2_given_play.py')):
    v=lib.walk(f,stage); fr=fr.join(v.rename({x:nm+'__'+x for x in v.columns if x not in lib.KEYS}),on=lib.KEYS,how='left',maintain_order='left')
S=pieces.PIECES['ship']; cp=pieces.PIECES['c_pie']; tp=pieces.PIECES['t_pos']
def run(label,base,extra):
    j=lib.evaluate(stage,fr,base,extra,label)
    print(f"{label:62s} both {lib.fmt(lib.gain(j))} | t {lib.gain(j,'targets')[0]:+.2f} c {lib.gain(j,'carries')[0]:+.2f}",flush=True)
print(stage)
run('C1 (c_pie, t_pos, ship)',[],cp+tp+S)
run('carry pie w/o chance to play (c_pie_np) in place of c_pie',[],['x8__c_pie_np']+tp+S)
run('carry pie, his own chance = 1 (c_pie_g) in place of c_pie',[],['g__c_pie_g']+tp+S)
run('no carry pie (team forecast alone: c_fc) in place of c_pie',[],['x8__c_fc']+tp+S)
run('no carry pie at all',[],tp+S)
run('position-mix pie w/o chance to play (t_pos_np) in place of t_pos',[],cp+['x8__t_pos_np']+S)
run('plain target pie w/o p (t_pie_np) in place of t_pos',[],cp+['x8__t_pie_np']+S)
run('no target pie at all',[],cp+S)
