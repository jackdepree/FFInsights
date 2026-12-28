import polars as pl, numpy as np
D='C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/pbp/'
c=pl.col
k=['game_id','season','season_type','qb_dropback','sack','xpass','down','ydstogo','passer_player_id','defteam','two_point_attempt','passer_id','score_differential','qtr']
p=pl.concat([pl.read_parquet(f'{D}season={y}/*.parquet',columns=k).with_columns(c('season').cast(pl.Int64)) for y in range(2016,2025)],how='vertical_relaxed').filter((c('season_type')=='REG')&(c('qb_dropback')==1)&(c('two_point_attempt')==0)&c('xpass').is_not_null()&c('down').is_not_null()).with_columns(must=(c('xpass')>=.8).cast(float),qb=c('passer_id').fill_null('x')+c('season').cast(str),df=c('defteam')+c('season').cast(str))
b=p.with_columns(dd=c('down').cast(pl.Int64).cast(str)+'_'+c('ydstogo').clip(1,15).cast(pl.Int64).cast(str))
def res(d,g,it=12):
    d=d.with_columns(y=c('sack').cast(float),m=c('must'))
    for _ in range(it):
        for x in g: d=d.with_columns(y=c('y')-c('y').mean().over(x),m=c('m')-c('m').mean().over(x))
    return d
for nm,g in(('qb+def',['qb','df']),('+down,dist',['qb','df','dd'])):
    d=res(b,g).with_columns(a=c('y')*c('m'),q=c('m')**2)
    G=d.group_by('game_id').agg(c('a').sum(),c('q').sum()).sort('game_id'); a,q=G['a'].to_numpy(),G['q'].to_numpy(); r=np.random.default_rng(1)
    w=r.integers(0,len(a),(4000,len(a))); t=a[w].sum(1)/q[w].sum(1)*100
    print(nm,round(a.sum()/q.sum()*100,2),np.percentile(t,[2.5,10,90,97.5]).round(2))
    s=d.group_by('season').agg((c('a').sum()/c('q').sum()*100).round(2).alias('v')).sort('season'); print(s['v'].to_list())
print('share of forced dropbacks whose down-distance is mixed',round(b.filter(c('must')==1).join(b.group_by('dd').agg(z=c('must').mean()),on='dd').select((c('z')<.95).mean()).item(),2))
