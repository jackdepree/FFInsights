import glob, polars as pl
N="C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse"
tot={'nickel':[0,0],'outside':[0,0]}; sm_all=0; sm_nick=0
for y in range(2021,2025):
    dc=pl.read_parquet(glob.glob(f"{N}/depth_charts/season={y}/*.parquet")[0]).drop_nulls(['gsis_id','week'])
    who={}; named=set()
    rows=list(dc.iter_rows(named=True))
    for r in rows:
        k=(int(r['week']),r['club_code']); g=r['gsis_id']
        if r['depth_position'] in ('NCB','NB'): who[(k,g)]='nickel'; named.add(k)
    for r in rows:
        k=(int(r['week']),r['club_code']); dp=r['depth_position']
        if dp in ('LCB','RCB') or (dp=='CB' and str(r['depth_team'])=='1'): who.setdefault((k,r['gsis_id']),'outside')
    pbp=pl.read_parquet(glob.glob(f"{N}/pbp/season={y}/*.parquet")[0],columns=['game_id','play_id','week','defteam','pass_attempt','sack','qb_spike','two_point_attempt','down','epa','air_yards','pass_location','pass_defense_1_player_id','interception_player_id','solo_tackle_1_player_id','assist_tackle_1_player_id'])
    pt=pl.read_parquet(glob.glob(f"{N}/participation/season={y}/*.parquet")[0],columns=['nflverse_game_id','play_id','defense_players','defense_personnel'])
    keep={(g,int(p)) for g,p,a,b in pt.iter_rows() if a and b}
    for r in pbp.iter_rows(named=True):
        if r['pass_attempt']!=1 or r['sack']!=0 or r['two_point_attempt']!=0 or r['down'] is None or r['air_yards'] is None or r['pass_location'] is None or r['qb_spike']!=0: continue
        k=(int(r['week']),r['defteam'])
        if k not in named or (r['game_id'],int(r['play_id'])) not in keep: continue
        g=r['pass_defense_1_player_id'] or r['interception_player_id'] or r['solo_tackle_1_player_id'] or r['assist_tackle_1_player_id']
        if not g: continue
        role=who.get((k,g)); sm=r['air_yards']<15 and r['pass_location']=='middle'
        sm_all+=sm; sm_nick+=sm and role=='nickel'
        if role: tot[role][0]+=sm; tot[role][1]+=1
for k,v in tot.items(): print(k,v,v[0]/v[1])
print('nickel share of short middle',sm_nick/sm_all,sm_nick,sm_all)
