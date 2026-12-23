"""The strategy chat's review (REVIEW.md). Run from the exploration's explore/ folder with its cache built."""
import sys,os,json; sys.path[:0]=[os.getcwd()]
import numpy as np, polars as pl
from measures import measures, game_stats, CHECKS
c=pl.col
rec=pl.read_parquet('cache/records.parquet'); games=pl.read_parquet('cache/games.parquet')
def real(s):
    r=rec.filter(c('season')==s).with_columns(sim=c('game_id').rank('dense').cast(pl.Int32)-1)
    return game_stats(r)
def gap(s): return games.filter(c('season')==s).sort('game_id')['gap'].to_numpy()
S=range(2019,2025)
R=[real(s) for s in S]; Rp=pl.concat([x.with_columns(sim=c('sim').cast(pl.Int64)+i*10**6) for i,x in enumerate(R)])
g=games.filter(c('season').is_between(2019,2024)); m=(g['home_score']-g['away_score']).abs().to_numpy()
print('games',len(g),Rp.height,'direct from scores: margin',m.mean().round(2),'by3',(m==3).mean().round(3),'by7',(m==7).mean().round(3),'17+',(m>=17).mean().round(3))
def pool(v): return pl.concat([pl.read_parquet(f'cache/sim_{v}_{s}_0_200.parquet').with_columns(sim=c('sim').cast(pl.Int64)+i*10**7) for i,s in enumerate(S)])
A,B=pool('A'),pool('B'); ma,mb,mr=measures(A),measures(B),measures(Rp)
rng=np.random.default_rng(0); bs=[measures(Rp[rng.integers(0,Rp.height,Rp.height)]) for _ in range(400)]
print('measure real A B se tA tB')
for ch,ms in CHECKS.items():
    print(ch)
    for k in ms:
        se=np.std([b[k] for b in bs]); a,b=(ma[k]-mr[k])/se,(mb[k]-mr[k])/se
        print(f'  {k:14s}{mr[k]:8.3f}{ma[k]:8.3f}{mb[k]:8.3f}{se:8.3f}{a:7.1f}{b:7.1f}', '***' if min(abs(a),abs(b))>3 else '')
# independent look at a "day": does the first half's surprise carry to the second?
S2=range(2012,2025)
def halves(frames,gaps):
    h=np.concatenate([f['half_margin'].to_numpy() for f in frames]).astype(float); t=np.concatenate([f['margin'].to_numpy() for f in frames]).astype(float); gp=np.concatenate(gaps)
    X=np.c_[np.ones(len(gp)),gp]; r=lambda y:y-X@np.linalg.lstsq(X,y,rcond=None)[0]
    a,b=r(h),r(t-h); return a,b
a,b=halves([real(s) for s in S2],[gap(s) for s in S2]); n=len(a)
bt=[(lambda i:np.corrcoef(a[i],b[i])[0,1])(rng.integers(0,n,n)) for _ in range(2000)]
print('halves real r',np.corrcoef(a,b)[0,1].round(3),np.quantile(bt,[.025,.975]).round(3),'sd halves',a.std().round(2),b.std().round(2))
fr=[pl.read_parquet(f'cache/sim_B_{s}_0_200.parquet').sort('sim') for s in S2]; x,y=halves(fr,[np.tile(gap(s),200) for s in S2]); print('halves B r',np.corrcoef(x,y)[0,1].round(3),x.std().round(2),y.std().round(2))
for n_,d in (('real',Rp),('B',B),('A',A)):
    h=(d['total']+d['margin'])/2; w=(d['total']-d['margin'])/2
    print(n_,'home/away points r',round(np.corrcoef(h,w)[0,1],3),'big plays r',round(np.corrcoef(d['big_h'],d['big_a'])[0,1],3), 'sd margin',round(d['margin'].std(),2), 'side pts sd', round(np.r_[h,w].std(),2))
