# Independent rebuild of H335 from raw tables; new injury = Out/Doubtful/reserve next week, not listed this week. And the slump k games before/after.
import polars as pl, numpy as np, glob
D='C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data'; Y=range(2016,2025); c=pl.col
def rd(p,cols): return pl.concat([pl.read_parquet(f,columns=cols) for y in Y for f in sorted(glob.glob(f'{D}/{p}/season={y}/*.parquet'))],how='diagonal_relaxed')
mv={'OAK':'LV','SD':'LAC','STL':'LA','WSH':'WAS','LAR':'LA'}; T=lambda x:c(x).replace(mv)
s=rd('raw/nflverse/snap_counts',['game_id','season','game_type','week','player','pfr_player_id','position','team','opponent','offense_pct','defense_pct']).filter(c('game_type')=='REG').with_columns(team=T('team'),opponent=T('opponent'))
ids=pl.read_parquet(glob.glob(f'{D}/raw/nflverse/player*/**/*.parquet',recursive=True)[0],n_rows=5) if False else None
inj=rd('raw/nflverse/injuries',['season','week','team','full_name','report_status','report_primary_injury','practice_primary_injury']).with_columns(team=T('team'))
norm=lambda e: e.str.to_lowercase().str.replace_all(r"[^a-z ]","").str.replace_all(r" (jr|sr|ii|iii|iv)$","")
inj=inj.with_columns(nm=norm(c('full_name')))
bad=c('report_primary_injury').fill_null('').str.contains('(?i)illness|not injury|rest')|c('practice_primary_injury').fill_null('').str.contains('(?i)illness|not injury|rest')
L=set(inj.select('season','week','team','nm').iter_rows()); O=set(inj.filter(c('report_status').is_in(['Out','Doubtful'])&~bad).select('season','week','team','nm').iter_rows())
eff=rd('tables/team_game/efficiency',['game_id','team','eff_plays','eff_epa']).with_columns(team=T('team'),v=c('eff_epa')/c('eff_plays'))
E={(g,t):v for g,t,v in eff.select('game_id','team','v').iter_rows()}
G=s.select('season','week','game_id','team','opponent').unique().sort('team','season','week')
seq={}
for r in G.iter_rows(named=True): seq.setdefault(r['team'],[]).append(r)
Z={}
for t,gs in seq.items():
    for sd in 'od':
        x=np.array([(-1 if sd=='o' else 1)*E.get((g['game_id'],t if sd=='o' else g['opponent']),np.nan) for g in gs])
        for j,g in enumerate(gs):
            if j>=11: Z[(t,g['season'],j,sd)]=np.nanmean(x[j-3:j])-np.nanmean(x[max(0,j-19):j-3])
sdv=np.nanstd(list(Z.values())); at={(t,g['season'],g['week']):j for t,gs in seq.items() for j,g in enumerate(gs)}
s=s.with_columns(nm=norm(c('player')),pct=pl.max_horizontal('offense_pct','defense_pct'),side=pl.when(c('offense_pct')>=c('defense_pct')).then(pl.lit('o')).otherwise(pl.lit('d'))).filter(c('pct')>=.5)
R=[]
for r in s.select('season','week','team','nm','position','side').iter_rows():
    y,w,t,nm,pos,sd=r; j=at[(t,y,w)]; gs=seq[t]
    if j+1>=len(gs) or gs[j+1]['season']!=y or (y,w,t,nm) in L: continue
    z=[Z.get((t,y if 0<=j+k<len(gs) and gs[j+k]['season']==y else -1,j+k,sd),np.nan)/sdv for k in (0,1,2,3,4,5)]
    R.append((y,w,t+str(y)+sd,pos,int((y,gs[j+1]['week'],t,nm) in O),*z))
d=pl.DataFrame(R,schema=['y','w','ts','pos','inj','z0','z1','z2','z3','z4','z5'],orient='row',infer_schema_length=None)
print(d.height,'rate',d['inj'].mean())
def fit(col,within):
    q=d.filter(c(col).is_not_nan()); Yv=q['inj'].to_numpy().astype(float); z=q[col].to_numpy()
    grp=['y','w','pos']+(['ts'] if within else [])
    M=[]
    for g in grp:
        u,i=np.unique(q[g].cast(pl.String).to_numpy(),return_inverse=True); M.append((i,len(u)))
    def dm(v):
        v=v.copy()
        for _ in range(60):
            for i,n in M: v-=(np.bincount(i,v,n)/np.bincount(i,minlength=n))[i]
        return v
    a,b=dm(z),dm(Yv); B=a@b/(a@a); u,i=np.unique(q['ts'].to_numpy(),return_inverse=True); S=np.bincount(i,a*(b-B*a)); se=np.sqrt(S@S)/(a@a)
    m=Yv.mean(); return '%+.1f%% (%+.1f to %+.1f)'%(100*B/m,100*(B-1.645*se)/m,100*(B+1.645*se)/m)
for k,n in zip(range(6),['3 games before (the test)','window ends 1 game later (includes the injury game)','2 later','3 later','4 later (all after)','5 later']): print(n,'| plain',fit(f'z{k}',0),'| within team-season',fit(f'z{k}',1))
