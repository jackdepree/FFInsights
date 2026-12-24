# Noise per change on ALL team-games (no real change singled out): the shipped before-and-after against a forecast.
import sys; sys.path.insert(0,sys.argv[1])
import numpy as np, polars as pl
from common import team_games,outcomes
tg=outcomes(team_games(2006)); rng=np.random.default_rng(1)
for o in ['off_epa','def_epa','ttt']:
    R=[]
    for (t,),d in tg.sort('team','season','week').partition_by('team',as_dict=True).items():
        v=d[o].cast(pl.Float64).to_numpy(); s=d['season'].to_numpy(); k=d['k'].to_numpy(); w=d['week'].to_numpy()
        for i in range(20,len(v)-3):
            if k[i]<4: continue
            for L in (1,2,4):
                if i+L>len(v) or s[i+L-1]!=s[i]: continue
                pre=v[i-4:i]; f=v[i-20:i-4]; po=v[i:i+L]
                if np.isnan(pre).any() or np.isnan(f).sum()>8 or np.isnan(po).any(): continue
                R.append((s[i],w[i],L,pre.mean(),np.nanmean(f),po.mean()))
    R=np.array(R)
    for L in (1,2,4):
        A=R[R[:,2]==L]; g=A[:,0]*100+A[:,1]
        # demean by season-week = compare with the rest of the league
        u,inv=np.unique(g,return_inverse=True); B=A[:,3:].copy()
        for j in range(3): B[:,j]-=(np.bincount(inv,B[:,j])/np.bincount(inv))[inv]
        did=[]
        for q in range(len(u)):
            ix=np.where(inv==q)[0]
            if len(ix)<8: continue
            for a in ix:
                o2=ix[ix!=a]; n=o2[np.argsort(abs(A[o2,4]-A[a,4]))[:5]]
                if A[a,0]>=2016: did.append((A[a,5]-A[a,3])-(A[n,5]-A[n,3]).mean())
        tr=A[:,0]<2016 if o!='ttt' else A[:,0]<2020; te=~tr
        X=B[:,:2]; b=np.linalg.lstsq(X[tr],B[tr,2],rcond=None)[0]; e=B[te,2]-X[te]@b
        sd1,sd2=np.std(did),e.std(); z=1.645+.8416
        print(o,'post',L,'n',te.sum(),'SD before-after %.3f forecast %.3f'%(sd1,sd2),'weights',b.round(2),'changes needed for .02/.03/.04:',[(int((z*sd1/x)**2),int((z*sd2/x)**2)) for x in (.02,.03,.04)])
c=pl.read_csv(sys.argv[1]+'/changes.csv',infer_schema_length=None)
print(c.columns); print(c.group_by('kind','role').agg(pl.len(),pl.col('post_len').mean()).sort('kind','role').head(30))
print('max season',c['season'].max(), tg['season'].max())
