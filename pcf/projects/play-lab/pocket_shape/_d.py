import numpy as np, search13 as s13, search11 as s, refit10
rows=s.screen_rows(); want=s13.target(); w=s.worst(rows,want)
top=s13.top(want)
print('screen rows',rows.shape,'| screen worst of best 1,10,60:',np.round(np.sort(w)[[0,9,59]],2), '| within 2.6:',int((w<=2.6).sum()))
for i in [*top[:5],75]:
    f=s.STORE/f'fine_{i}.npy'
    fr=np.load(f) if f.exists() else None
    print(i,'screen', np.round(rows[i][:10]*np.r_[[100]*7,1,1,1],1).tolist(), round(float(w[i]),2))
    if fr is not None: print(i,'fine  ', np.round(fr[:10]*np.r_[[100]*7,1,1,1],1).tolist(), round(float(s.worst(fr[None],want)[0]),2))
q=np.array(refit10.target()['throw_q'],np.float32); t=refit10.target()
c=s13.combos()[top[0]]
for n,seed in ((2000,11),(2000,14),(20000,11),(20000,14),(10000,12)):
    o=s13.play(4,c,n,seed,q); g=s.ten(o,t['scramble'])
    print(n,seed,np.round(g[:10]*np.r_[[100]*7,1,1,1],1).tolist())
