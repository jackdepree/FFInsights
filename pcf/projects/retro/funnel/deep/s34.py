"""Steps 3-4 table for one stage and one kept set: the stack vs the shipped forecast, and each piece's increment beside the others, each cut by season, position, target, by player (weeks+players interval, leave out the ten who help most) and the players who carry it."""
import sys
sys.path.insert(0,'deep')
import lib, pieces, polars as pl, numpy as np
c=pl.col
stage=sys.argv[1]; keep=sys.argv[2].split(','); tag=sys.argv[3]
fr=pieces.frame(stage)
rows=lib.data(stage)['rows'].select(*lib.KEYS,'team')
out=open(f'deep/out/s34_{tag}_{stage}.txt','w',encoding='utf-8')
def say(*a):
    t=' '.join(str(x) for x in a); print(t,flush=True); out.write(t+'\n')
def report(name,j):
    g=lib.gain(j)
    say(f"== {name}: both {lib.fmt(g)} | targets {lib.gain(j,'targets')[0]:+.2f} carries {lib.gain(j,'carries')[0]:+.2f}")
    res=lib.cut(j)
    for yy in ('opps','targets','carries'):
        say('   '+yy+': '+'; '.join(f"{k} {res[(k,yy)][0]:+.2f}" for k in ('2019','2020','2021','2022','RB','WR','TE') if (k,yy) in res))
    say('   two-way (weeks and players):',lib.fmt(lib.gain_two_way(j)),'| players only:',lib.fmt(lib.gain_players_only(j)))
    g10,top=lib.leave_top_out(j,10); say('   leave out the 10 players who help most:',lib.fmt(g10))
    bp=lib.by_player(j)
    npl=bp.height; sv=bp['save'].to_numpy(); tot=sv.sum()
    pos_players=int((sv>0).sum())
    say(f"   {npl} players; {pos_players} improved; the top 10 hold {100*bp.head(10)['save'].sum()/tot:.0f}% of the net saving, top 50 {100*bp.head(50)['save'].sum()/tot:.0f}%")
j_full=lib.evaluate(stage,fr,[],pieces.cols(keep),f's34 {tag} full')
report('STACK '+','.join(keep)+' vs shipped',j_full)
for n in keep:
    j=pieces.increment(stage,fr,keep,n,f's34 {tag} piece {n}')
    report(f'PIECE {n} beside the others',j)
    if n==keep[-1] or True:
        bp=lib.by_player(j).head(5).join(rows.unique(['gsis_id']).select('gsis_id','team'),on='gsis_id',how='left')
        say('   top players (id, pos, games, saving share, own gain %):',[(r['gsis_id'],r['pos'],r['games'],round(r['share_of_saving'],2),round(r['gain_pct'],1)) for r in bp.to_dicts()])
out.close()
