import polars as pl
c=pl.col;D='C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/interim/coverage/'
p=pl.read_parquet(D+'probs.parquet',columns=['row','grp','p_hidden','known','truth','season']); t=pl.read_parquet(D+'throws.parquet',columns=['row','rp','air_yards'])
k=p.filter(c('known')).with_columns(rk=c('p_hidden').rank('ordinal',descending=True).over('row')).filter(c('truth')).join(t,on='row')
f=lambda d:(d.height,*[round((d['rk']<=n).mean()*100,1) for n in(1,2,3)])
print('all',f(k))
for g in('CB','S','LB','DL'): print(g,f(k.filter(c('grp')==g)))
print('CB on WR',f(k.filter((c('grp')=='CB')&(c('rp')=='WR'))),'not DL',f(k.filter(c('grp')!='DL')))
