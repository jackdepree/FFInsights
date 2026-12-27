import glob,os,polars as pl
D=os.environ['PCF_DATA_DIR']; c=pl.col
pl.Config.set_tbl_rows(60); pl.Config.set_tbl_cols(20); pl.Config.set_tbl_width_chars(170)
r=pl.concat([pl.read_parquet(f) for f in sorted(glob.glob(f'{D}/raw/nflverse/rosters/**/*.parquet',recursive=True))],how='diagonal_relaxed') if glob.glob(f'{D}/raw/nflverse/rosters/**/*.parquet',recursive=True) else None
nm=r.select('gsis_id','full_name').drop_nulls().unique('gsis_id',keep='last')
h=pl.read_parquet(glob.glob(f'{D}/outputs/war/2793e278*/history.parquet')[0]).filter(c('season').is_between(2021,2024))
b=pl.concat([pl.read_parquet(f,columns=['season','season_type','play_type','rusher_player_id','epa','down','posteam','qb_scramble','rush_touchdown','fumble_lost']) for s in range(2021,2025) for f in glob.glob(f'{D}/raw/nflverse/pbp/**/*{s}*.parquet',recursive=True)],how='diagonal_relaxed').filter((c('play_type')=='run')&c('epa').is_not_null())
rb=h.filter(c('group')=='RB')
t=rb.group_by('gsis_id').agg(season=c('season_points').sum(),fwd=c('forward_points').sum(),plays=c('plays').sum(),voe=c('voe_points').sum()).filter(c('plays')>=600).with_columns(r_season=c('season').rank('ordinal',descending=True),r_fwd=c('fwd').rank('ordinal',descending=True),r_play=(c('season')/c('plays')).rank('ordinal',descending=True),r_voe=c('voe').rank('ordinal',descending=True)).join(nm,on='gsis_id',how='left')
ids=t['gsis_id'].to_list()
x=b.filter(c('rusher_player_id').is_in(ids)&(c('season_type')=='REG'))
own=x.group_by('rusher_player_id','season','posteam').agg(n=pl.len(),e=c('epa').sum())
allb=b.filter((c('season_type')=='REG')&(c('qb_scramble')!=1)&c('rusher_player_id').is_in(rb['gsis_id'].unique().to_list())).group_by('season','posteam').agg(N=pl.len(),E=c('epa').sum())
z=own.join(allb,on=['season','posteam']).with_columns(mate=(c('E')-c('e'))/(c('N')-c('n'))).group_by('rusher_player_id').agg(runs=c('n').sum(),own=(c('e').sum()/c('n').sum()),mates=((c('mate')*c('n')).sum()/c('n').sum()))
t=t.join(z,left_on='gsis_id',right_on='rusher_player_id',how='left').with_columns(gap=c('own')-c('mates'))
t=t.with_columns(r_gap=c('gap').rank('ordinal',descending=True))
print(t.height); print(t.filter((c('r_season')<=14)|c('full_name').str.contains('Henry|Barkley|Josh Jacobs|Kamara|Ekeler|Conner|McCaffrey')).sort('r_season').select('full_name','plays','r_season','r_fwd','r_play','r_voe',c('season').round(0),c('voe').round(1),c('own').round(3),c('mates').round(3),c('gap').round(3),'r_gap'))
print(h.group_by('group').agg(pl.len(),c('season_points').std().round(1).alias('sd_season'),c('season_points').max().round(0).alias('max'),c('multiplier').mean().round(3)).sort('group'))
