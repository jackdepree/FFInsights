import os,numpy as np,polars as pl
D=os.environ['PCF_DATA_DIR']; c=pl.col; L=[]
pos=pl.concat([pl.read_parquet(f'{D}/raw/nflverse/rosters/season={y}').select('gsis_id','position',season=pl.lit(y)) for y in range(1999,2025) if os.path.isdir(f'{D}/raw/nflverse/rosters/season={y}')],how='diagonal_relaxed').filter(c('position').is_in(['RB','FB','HB'])).select('gsis_id','season').unique()
for y in range(1999,2025):
    d=pl.read_parquet(f'{D}/raw/nflverse/pbp/season={y}',columns=['season','season_type','play_type','qb_scramble','rusher_player_id','posteam','epa'])
    L.append(d.filter((c('season_type')=='REG')&(c('play_type')=='run')&(c('qb_scramble').fill_null(0)!=1)&c('epa').is_not_null()).select(season=pl.lit(y),g='rusher_player_id',t='posteam',e='epa'))
r=pl.concat(L).with_columns(season=c('season').cast(pl.Int64)).join(pos.rename({'gsis_id':'g'}).with_columns(c('season').cast(pl.Int64)),on=['g','season'],how='semi')
r=r.with_columns(e=c('e')-c('e').mean().over('season'))
b=r.group_by('season','g','t').agg(n=pl.len(),s=c('e').sum()).with_columns(N=c('n').sum().over('season','t'),S=c('s').sum().over('season','t'))
b=b.with_columns(m=c('N')-c('n'),own=c('s')/c('n'),mate=(c('S')-c('s'))/(c('N')-c('n'))).filter((c('n')>=50)&(c('m')>=50)).sort('n',descending=True).unique(['season','g'],keep='first')
nx=r.group_by('season','g').agg(n2=pl.len(),y=c('e').mean()).filter(c('n2')>=50).with_columns(season=c('season')-1)
p=b.join(nx,on=['season','g']); print('pairs',len(p))
def fit(q,cols):
    X=np.column_stack([np.ones(len(q))]+[q[k].to_numpy() for k in cols]); w=np.sqrt(1/(1/q['n'].to_numpy()+1/q['n2'].to_numpy())); return np.linalg.lstsq(X*w[:,None],q['y'].to_numpy()*w,rcond=None)[0][1:]
rng=np.random.default_rng(1)
def rep(name,q,k=600):
    q=q.with_columns(gap=c('own')-c('mate'),cl=c('season').cast(pl.Utf8)+c('t')); G=[x for _,x in q.group_by('t')]
    for cols in(['gap','own'],['own','mate']):
        B=np.array([fit(pl.concat([G[i] for i in rng.integers(0,len(G),len(G))]),cols) for _ in range(k)]); print(name,len(q),cols,fit(q,cols).round(2),np.quantile(B,[.025,.975],axis=0).round(2).T.tolist())
rep('all',p); rep('1999-2015',p.filter(c('season')<=2015)); rep('2016+',p.filter(c('season')>=2016))
