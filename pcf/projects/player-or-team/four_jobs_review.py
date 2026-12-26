import polars as pl,glob,os,numpy as np
c=pl.col;B=os.environ['PCF_DATA_DIR']+'/outputs/voe/'
n=pl.read_parquet(B+'dbad2fdd4a5d4363808b90ba7ce8955f/history.parquet')
print(n['season'].min(),n['season'].max(),n['job'].unique().to_list(), 'dups',n.height-n.unique(['gsis_id','season','job','train_end']).height)
rng=np.random.default_rng(1)
def rep(h,lab):
    d=h.filter((c('job')=='run_d')&(c('chances')>=300)); 
    d=d.sort('chances',descending=True).unique(['gsis_id','season'],keep='first')
    for col in ('value',):
        j=d.join(d.with_columns(season=c('season')-1),on=['gsis_id','season'],suffix='2').drop_nulls([col,col+'2']); a,b=j[col].to_numpy(),j[col+'2'].to_numpy()
        z=[np.corrcoef(a[i],b[i])[0,1] for i in rng.integers(0,len(a),(1000,len(a)))]
        print(lab,col,round(np.corrcoef(a,b)[0,1],3),np.percentile(z,[5,95]).round(2),len(a))
rep(n,'v3')
for f in glob.glob(B+'*/history.parquet'):
    h=pl.read_parquet(f)
    if 'job' in h.columns and h.height==n.height and 'dbad2f' not in f:
        j=n.join(h,on=['gsis_id','season','job'],suffix='_o',how='full',coalesce=True)
        print(os.path.basename(os.path.dirname(f))[:8],j.height,'differ >1e-6 by job:',{k:int(((g['value']-g['value_o']).abs()>1e-6).sum()) for (k,),g in j.group_by('job')}); rep(h,'  old')
b1=pl.read_csv('projects/war/build/board_2024.csv',infer_schema_length=None);b2=pl.read_csv('projects/war/build/board_2024_v2.csv',infer_schema_length=None)
same=all((b1[k].round(3) if b1[k].dtype==pl.Float64 else b1[k]).equals((b2[k].round(3) if b2[k].dtype==pl.Float64 else b2[k].cast(b1[k].dtype))) for k in b1.columns); print('board unchanged',b1.shape,b2.shape,same)
