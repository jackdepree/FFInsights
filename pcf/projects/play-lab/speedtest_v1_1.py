import sys,time,numpy as np
W=sys.argv[1]  # the play lab's explore folder, with its interim files in place
sys.path.insert(0,W); sys.dont_write_bytecode=True
import sim,sim2
import search2 as s
from real import OUT
from multiprocessing import Pool
V={'as built':None,'real rusher speeds':([9.,8.2,9.],[8.,7.5,8.5],{}),
   'real speeds, both sides':([9.,8.2,9.],[8.,7.5,8.5],dict(block_speed=6.5,block_acc=7.,back_speed=9.,back_acc=8.5))}
def init(v):
    if V[v]:
        t,a,f=V[v]; sim.TOP[:]=t; sim.ACC[:]=a; sim.FIXED.update(f)
def go(b): return s.evaluate((b,1000,51,(4,)))
def main():
    s.RANGES['R']=(1.,4.,False)
    g=np.random.default_rng(3); m=np.load(OUT/'more2_sets.npy'); near=m[g.choice(len(m),240,replace=False)]
    wide=s.settings(400,99); sets=np.concatenate([wide,near])
    for v in V:
        t=time.time()
        with Pool(4,init,(v,)) as p: r=np.concatenate(p.map(go,[sets[i:i+10] for i in range(0,len(sets),10)],chunksize=1))
        x=s.misses(r); w=x[:,:7].max(1); a=x.max(1); i=w.argmin()
        print(f'\n{v}: {time.time()-t:.0f}s; seven within 2: {(w<=2).sum()}, within 2.6: {(w<=2.6).sum()}, all ten within 2: {(a<=2).sum()} of {len(sets)}; closest seven {w[i]:.2f}, closest ten {a.min():.2f}')
        print('  closest:',(100*r[i,:7]).round(1),'sack times',r[i,7:].round(2),'knobs',sets[i].round(2))
        o=np.argsort(w)[:20]; print('  best 20 middle:',(100*np.median(r[o,:7],0)).round(1),np.median(r[o,7:],0).round(2),flush=True)
if __name__=='__main__':
    t=s.target(); print('real',np.round(100*np.array(t['target']),1),np.round(t['times'],2),'bars',np.round(100*np.array(t['tol']),1)); main()
