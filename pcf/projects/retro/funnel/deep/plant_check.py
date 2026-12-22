"""Planted-effect check for the by-player tools: nothing planted, a broad 1% effect, and a 1% effect that sits in five players only.
The fake: the try's prediction is the baseline's moved a fraction d of the way to what happened, on chosen rows."""
import sys
sys.path.insert(0,'deep')
import lib, pieces, polars as pl, numpy as np
c=pl.col
stage='haiku'
fr=pieces.frame(stage)
j0=lib.evaluate(stage,fr,[],pieces.cols(['pie','c_act','t_pos','ship']),'plant check base')
# make a baseline-vs-baseline frame: try = baseline
j=j0.with_columns(a_targets=c('b_targets'),a_carries=c('b_carries'))
rng=np.random.default_rng(5)
noise_t=rng.normal(size=j.height); noise_c=rng.normal(size=j.height)
def planted(j,rows_mask,d):
    """A noisy fake signal s = what happened - baseline + noise (half as big as the miss itself); the try adds d*s on the chosen rows."""
    st=(j['targets']-j['b_targets']).to_numpy(); sc=(j['carries']-j['b_carries']).to_numpy()
    s_t=st+0.5*noise_t*st.std(); s_c=sc+0.5*noise_c*sc.std()
    m=rows_mask.astype(float)
    return j.with_columns(a_targets=pl.Series(j['b_targets'].to_numpy()+d*m*s_t),a_carries=pl.Series(j['b_carries'].to_numpy()+d*m*s_c))
n=j.height
def solve_d(mask,target_pct):
    lo,hi=0.0,1.0
    for _ in range(40):
        mid=(lo+hi)/2
        g=lib.gain(planted(j,mask,mid))[0]
        lo,hi=(mid,hi) if g<target_pct else (lo,mid)
    return (lo+hi)/2
allm=np.ones(n,bool)
players=j['gsis_id'].to_numpy()
ids,counts=np.unique(players,return_counts=True)
five=ids[np.argsort(-counts)[:5]]
fivem=np.isin(players,five)
cases={'nothing planted':planted(j,allm,0.0),
       'broad 1% (every row)':planted(j,allm,solve_d(allm,1.0)),
       '1% sitting in 5 players':planted(j,fivem,solve_d(fivem,1.0))}
for name,jj in cases.items():
    print(f"{name:26s} weeks only {lib.fmt(lib.gain(jj))}")
    print(f"{'':26s} weeks+players {lib.fmt(lib.gain_two_way(jj))} | players only {lib.fmt(lib.gain_players_only(jj))}")
    g,top=lib.leave_top_out(jj,10); print(f"{'':26s} leave out the 10 who help most {lib.fmt(g)}")
