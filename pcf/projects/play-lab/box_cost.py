"""What one more man in the box costs a run, 2021-2024: REAL_RUNS.md. Set PCF_DATA_DIR."""
import glob,re,numpy as np,polars as pl
import os; R=os.environ['PCF_DATA_DIR']+'/raw/nflverse/'

L=[]
for y in range(2021,2025):
    pa=pl.read_parquet(glob.glob(R+f'participation/season={y}/*.parquet')[0]).select('nflverse_game_id','play_id','defenders_in_box','offense_personnel').with_columns(pl.col('play_id').cast(pl.Float64))
    f=[g for g in glob.glob(R+f'*/season={y}/*.parquet') if os.path.basename(os.path.dirname(os.path.dirname(g))) in('pbp','play_by_play')][0]
    b=pl.read_parquet(f,columns=['game_id','play_id','rush_attempt','qb_scramble','qb_kneel','rusher_player_id','yards_gained','down','ydstogo','yardline_100','posteam','defteam','score_differential','wp','shotgun','season','rusher_player_name','passer_player_id','two_point_attempt']).with_columns(pl.col('play_id').cast(pl.Float64))
    r=pl.read_parquet(glob.glob(R+f'rosters/season={y}/*.parquet')[0]) if glob.glob(R+f'rosters/season={y}/*.parquet') else None
    j=b.join(pa,left_on=['game_id','play_id'],right_on=['nflverse_game_id','play_id'])
    L.append(j.with_columns(pl.col('play_id').cast(pl.Float64),pl.col('defenders_in_box').cast(pl.Float64)))
d=pl.concat(L,how='vertical_relaxed').filter((pl.col('rush_attempt')==1)&(pl.col('qb_scramble')==0)&(pl.col('qb_kneel')==0)&pl.col('down').is_not_null()&(pl.col('yardline_100')>=40)&pl.col('defenders_in_box').is_between(6,8))
qb=set(pl.concat([x.select('passer_player_id') for x in L])['passer_player_id'].drop_nulls().value_counts().filter(pl.col('count')>50)['passer_player_id'])
d=d.filter(~pl.col('rusher_player_id').is_in(list(qb)))
def n(s,k):
    m=re.search(rf'(\d+) {k}\b',s or ''); return int(m.group(1)) if m else 0
d=d.with_columns(pl.col('offense_personnel').map_elements(lambda s:n(s,'TE')+n(s,'FB')+max(0,n(s,'RB')-1)+max(0,(n(s,'OL') or (n(s,'T')+n(s,'G')+n(s,'C')) or 5)-5),return_dtype=pl.Int64).alias('ext')).filter(pl.col('ext').is_between(0,3))
print(len(d)); print(d.group_by('ext','defenders_in_box').agg(pl.len().alias('n'),pl.col('yards_gained').mean().round(2).alias('yd'),(pl.col('yards_gained')<=0).mean().round(3).alias('stuffed')).sort('ext','defenders_in_box').rows())
def fit(cols,y,cl):
    X=np.column_stack(cols); X=X-X.mean(0); X=np.column_stack([np.ones(len(X)),X]); G=np.linalg.pinv(X.T@X); b=G@X.T@y; e=y-X@b
    u,i=np.unique(cl,return_inverse=True); S=np.zeros((len(u),X.shape[1])); np.add.at(S,i,X*e[:,None]); return b[1],1.645*(G@(S.T@S)@G)[1,1]**.5
c=lambda k:d[k].cast(pl.Float64).fill_null(0).to_numpy()
dum=lambda k:[ (d[k].to_numpy()==v).astype(float) for v in d[k].unique().sort().to_list()[1:]]
box=c('defenders_in_box'); cl=d['game_id'].to_numpy()
d=d.with_columns((pl.col('posteam')+pl.col('season').cast(pl.String)).alias('ts'),(pl.col('defteam')+pl.col('season').cast(pl.String)).alias('ds'))
ctl=dum('down')+[c('ydstogo'),np.minimum(c('ydstogo'),3),c('yardline_100'),c('score_differential'),c('wp'),c('shotgun')]
for nm,y in (('yards capped at 5',np.minimum(c('yards_gained'),5)),('yards',c('yards_gained')),('stuffed',(c('yards_gained')<=0)*100.)):
    for lab,cols in (('raw',[box]),('+extra blockers',[box]+dum('ext')),('+situation',[box]+dum('ext')+ctl),('+teams',[box]+dum('ext')+ctl+dum('ts')+dum('ds'))):
        b,h=fit(cols,y,cl); print(f'{nm:18s}{lab:18s}{b:6.2f} ({b-h:.2f} to {b+h:.2f})')
