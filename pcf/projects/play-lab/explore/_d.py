import numpy as np, search as S
rows=np.load(S.OUT/'screen.npy'); sets=S.settings(); m=S.misses(rows); w=m.max(1); t=S.target()
o=np.argsort(w)[:40]
for i in o[:8]: print(round(float(w[i]),2), np.round(100*rows[i],1), sets[i].round(2))
print('tol',np.round(100*np.array(t['tol']),1))
signed=(rows[o]-np.array(t['target']))/np.array(t['tol'])
print('mean signed miss of best 40', signed.mean(0).round(2))
print('knobs of best 40 q10/50/90'); 
for j,n in enumerate(S.RANGES): print(n, np.quantile(sets[o,j],[.1,.5,.9]).round(2))
