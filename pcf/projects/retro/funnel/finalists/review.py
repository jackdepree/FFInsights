"""Strategy chat's review of the deep dive: every stack with the 2016 rows (where the shipped columns are empty) left out of the fit.
usage: python rev3.py <funnel dir> haiku|sonnet"""
import sys, collections
sys.path[:0]=[sys.argv[1]+'/deep',sys.argv[1]]
import numpy as np, polars as pl, lib, core, measure as _m  # noqa
c=pl.col; F=sys.argv[1]+'/'; st=sys.argv[2]; D=lib.data(st)
W=lib.walk(F+'winners_base.py',st); K=['gsis_id','game_id']
def add(f,o=None):
    x=lib.walk(F+f,st); return x
P,Kn,Mx,C1=[lib.walk(F+f,st) for f in ('round2/rev2_play_discount.py','round2/r2-3_chg_room_kernel.py','round2/r2-4_posmix_shrunk.py','deep/cand1_carrypie_posmix_ship.py')]
A=W
for x in (P,Kn,Mx,C1.select(*K,'t_ship','c_ship')): A=A.join(x,on=K,how='left')
p,k,m=[[z for z in x.columns if z not in K] for x in (P,Kn,Mx)]
al=[z for z in W.columns if z not in K]; sh=['t_ship','c_ship']
T=core.fold_tables(D,A)
def fit(t,s,y,cols,frm):
    X=[t[f'raw_{y}'].to_numpy().astype(float),t['nohist'].to_numpy().astype(float)]
    u=[z for z in cols if not z.startswith('c_' if y=='targets' else 't_')]
    X=np.nan_to_num(np.column_stack(X+[t[z].fill_null(0.).to_numpy().astype(float) for z in u]))
    pos=t['pos'].to_numpy(); se=t['season'].to_numpy(); tr=t['played'].to_numpy()&(se<s)&(se>=frm); o=np.zeros(t.height); yy=t[y].to_numpy().astype(float)
    for q in core.POS:
        g=pos==q; o[g]=np.clip(core.M.predict(core.M.ols(X[g&tr],yy[g&tr]),X[g]),0,None)
    return o
def err(cols,frm):
    E=[]
    for t in T:
        s=int(t['s'][0]); te=t['played'].to_numpy()&(t['season'].to_numpy()==s)
        a={y:fit(t,s,y,cols,frm)[te]-t[y].to_numpy()[te] for y in core.TARGETS}
        E.append(np.stack([a['targets']**2,a['carries']**2,(a['targets']+a['carries'])**2]))
    return np.concatenate(E,1)
j=pl.concat([t.filter(c('played')&(c('season')==c('s'))).select('gsis_id','gw','season','pos') for t in T]); gw=j['gw'].to_numpy(); pid=j['gsis_id'].to_numpy(); se=j['season'].to_numpy()
def line(a,b,lab):
    g=[core.gain_line(a[i],b[i],gw,.98) for i in range(3)]
    d=b[2]-a[2]; u,iv=np.unique(pid,return_inverse=True); sa,sb=np.bincount(iv,a[2]),np.bincount(iv,b[2]); r=np.random.default_rng(7)
    w=r.multinomial(len(u),np.full(len(u),1/len(u)),1000); q=np.quantile(1-(w@sa)/(w@sb),[.01,.99])*100
    top=np.argsort(sa-sb)[:10]; kp=~np.isin(iv,top)
    ys=' '.join(f"{y}:{100*(1-a[2][se==y].sum()/b[2][se==y].sum()):+.2f}" for y in np.unique(se))
    print(f"{lab:46s} T {g[0][0]:+.2f} C {g[1][0]:+.2f} both {g[2][0]:+.2f} ({g[2][1]:+.2f},{g[2][2]:+.2f}) players({q[0]:+.2f},{q[1]:+.2f}) less10 {100*(1-a[2][kp].sum()/b[2][kp].sum()):+.2f} {ys}")
print('==',st); b16,b17=err([],2016),err([],2017)
print('check: base fit 2016 should be +3.60 / +3.47'); line(err(al,2016),b16,'six winners, fit 2016'); line(b17,b16,'shipped fit 2017 vs shipped fit 2016')
S={'six winners':al,'six + discount':al+p,'carry pie+mix pie':['c_pie','t_pos'],'cand1 (those + ship col)':['c_pie','t_pos']+sh,'carry split+mix pie':['c_act','t_pos'],'carry pie+split+mix':['c_pie','c_act','t_pos'],'cand2 (that + ship col)':['c_pie','c_act','t_pos']+sh,'carry split only':['c_act'],'carry pie only':['c_pie'],'mix pie only':['t_pos']}
E={n:err(v,2017) for n,v in S.items()}
print('-- both sides fit from 2017')
for n in S: line(E[n],b17,n)
print('-- against the real shipped (fit from 2016)')
for n in ('six winners','carry pie+mix pie','carry pie+split+mix'): line(E[n],b16,n)
print('-- increments, both fit from 2017')
line(E['six + discount'],E['six winners'],'discount beside six'); line(E['carry pie+split+mix'],E['carry pie+mix pie'],'split beside pie+mix'); line(E['carry pie+split+mix'],E['carry split+mix pie'],'pie beside split+mix'); line(E['six winners'],E['carry pie+split+mix'],'other three beside the 3')
B=S['carry pie+split+mix']
line(E['carry pie+split+mix'],err(['c_pie','c_act'],2017),'mix pie beside pie+split'); line(err(B+k,2017),E['carry pie+split+mix'],'room kernel beside the 3'); line(err(B+m,2017),E['carry pie+split+mix'],'shrunk mix beside the 3'); line(E['cand2 (that + ship col)'],E['carry pie+split+mix'],'ship col beside the 3')
