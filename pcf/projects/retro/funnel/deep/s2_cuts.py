import sys
sys.path.insert(0,'deep')
import lib, polars as pl, numpy as np
c=pl.col
stage=sys.argv[1]; piece=sys.argv[2]
wb=lib.walk('winners_base.py',stage); pn=lib.walk('deep/x6_plain.py',stage)
k=lib.walk('round2/r2-3_chg_room_kernel.py',stage); m=lib.walk('round2/r2-4_posmix_shrunk.py',stage)
fr=lib.merged(stage,{'b':wb,'p':pn,'k':k,'m':m})
allb=[x for x in fr.columns if x.startswith('b__')]
S=['p__t_ship','p__c_ship']
ex={'kernel':['k__c_chg_room_kernel','k__t_chg_room_kernel'],'mix':['m__t_shr_mix']}[piece]
j=lib.cross(stage,fr,allb+S,ex,f's2 cuts {piece}',try_from=2016,base_from=2016,baseline_cols=allb+S)
print(stage,piece,'overall',lib.fmt(lib.gain(j)))
res=lib.cut(j)
for (name,y),g in res.items():
    if y=='opps' or name in ('all','RB','WR','TE'):
        print(f"{name:10s} {y:8s} {lib.fmt(g)}")
print('two-way (weeks and players) 90%:',lib.fmt(lib.gain_two_way(j)),' players only:',lib.fmt(lib.gain_players_only(j)))
g,top=lib.leave_top_out(j,10); print('without the 10 players who help most:',lib.fmt(g))
bp=lib.by_player(j).head(10)
print(bp)
tot=lib.by_player(j)
print('players',tot.height,'share of saving from top 10',float(bp['share_of_saving'].sum()), 'top 50', float(lib.by_player(j).head(50)['share_of_saving'].sum()))
