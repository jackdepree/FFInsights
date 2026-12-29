import sys,json,numpy as np,pandas as pd,glob
W=sys.argv[1]  # the play lab's explore folder
sys.path.insert(0,W); sys.dont_write_bytecode=True
import sim
from forecast import kept_settings,throws
from real import DATA
from multiprocessing import Pool
Q=[.1,.25,.5,.75,.9]
def one(a):
    k,dt=a; dr=sim.draws(4000,33); q=throws(); o={}
    for n in(3,4,5,6):
        r=sim.run(n,dr,q,k,dt=dt); s=np.asarray(r['sack']).ravel().astype(bool); o[n]=np.asarray(r['time']).ravel()[s]
    return o
def main():
    m=pd.read_csv('matched.csv')
    m=m[m.game_id.str.startswith('2024')]
    def part(y): return pd.concat([pd.read_parquet(f,columns=['nflverse_game_id','play_id','number_of_pass_rushers','time_to_throw']) for f in glob.glob(f'{DATA}/raw/nflverse/participation/season={y}/*.parquet')]).rename(columns={'nflverse_game_id':'game_id'})
    x=m.merge(part(2024),on=['game_id','play_id'],how='left')
    print('rushers',x.number_of_pass_rushers.value_counts(dropna=False).to_dict(),'charted times',x[x.time_to_throw.notna()][['seconds','time_to_throw']].values.tolist())
    x=x[(x.seconds>1)&(x.passer_player_name!='S.Barkley')]; y=x.seconds.values
    print('CEO n',len(y),'mean',y.mean().round(2),'sd',y.std(ddof=1).round(2),'quantiles',np.quantile(y,Q).round(2),'under 2.5',(y<2.5).mean().round(2),'over 4',(y>=4).mean().round(2),'range',y.min(),y.max())
    print('by rushers',x.groupby('number_of_pass_rushers').seconds.agg(['size','mean','median']).round(2).to_string())
    rng=np.random.default_rng(1); b=[rng.choice(y,len(y)) for _ in range(4000)]; print('80% mean',np.quantile([v.mean() for v in b],[.1,.9]).round(2),'median',np.quantile([np.median(v) for v in b],[.1,.9]).round(2))
    mix=x.number_of_pass_rushers.clip(3,6).value_counts(normalize=True).to_dict(); print(mix)
    P=[]
    for yr in(2023,2024):
        a=pd.concat([pd.read_parquet(f,columns=['game_id','play_id','sack','season_type']) for f in glob.glob(f'{DATA}/raw/nflverse/pbp/season={yr}/*.parquet')]); P.append(a[(a.sack==1)&(a.season_type=='REG')].merge(part(yr),on=['game_id','play_id']))
    t=pd.concat(P).time_to_throw.dropna().astype(float); print('charted sacks in data n',len(t),'mean',t.mean().round(2),np.quantile(t,Q).round(2))
    with Pool(4) as p:
        for dt in(.05,.025):
            R=p.map(one,[(k,dt) for k in kept_settings()]); S=[]
            for o in R:
                v=np.concatenate([o[n] for n in o]); w=np.concatenate([np.full(len(o[n]),mix.get(n,0)/max(len(o[n]),1)) for n in o]); i=v.argsort(); c=w[i].cumsum()/w.sum()
                S.append([np.average(v,weights=w)]+[v[i][np.searchsorted(c,z)] for z in Q]+[w[v<2.5].sum()/w.sum(),w[v>=4].sum()/w.sum()])
            S=np.array(S); print('sim',dt,'mean,q10-90,<2.5,>=4 middle',np.median(S,0).round(2),'low',S.min(0).round(2),'high',S.max(0).round(2))
if __name__=='__main__': main()
