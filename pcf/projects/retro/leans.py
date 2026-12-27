import re,collections
t=open('HUNCHES.md',encoding='utf-8').read().splitlines()
num=r'([+\-−–]?\d+(?:\.\d+)?)'
C=collections.Counter(); pos=neg=0; ex=[]
for l in t:
    if not re.match(r'\| H\d+ ',l): continue
    f=l.split('|')
    if len(f)<13: continue
    v=re.sub(r'[*]','',f[10]).strip().lower(); 
    k='unclear, leaning held' if v.startswith('unclear') and re.search(r'lean\w* (toward )?(held|yes|for|toward|the ceo)',v) else 'unclear, leaning failed' if v.startswith('unclear') and 'fail' in v else 'unclear' if v.startswith('unclear') else v.split()[0].strip(',.;(:') if v else '?'
    C[k]+=1
    if k.startswith('unclear'): ex.append((f[1].strip(),v[:110]))
print(C)
for e in ex[-45:]: print(e)
R=collections.Counter()
for p in('FINDINGS.md','IDEAS.md'):
    for l in open(p,encoding='utf-8'):
        if not re.match(r'\| [FI]\d+ ',l): continue
        for m in re.finditer(r'([+\-−]\d+(?:\.\d+)?)(?:%| points?)? \(([+\-−]?\d+(?:\.\d+)?)%? to ([+\-−]?\d+(?:\.\d+)?)%?\)',l):
            a,b,c=[float(x.replace('−','-')) for x in m.groups()]
            if not b<=a<=c or b==c: continue
            R[p,'clear +' if b>0 else 'clear -' if c<0 else 'cross, leans +' if a/(c-b)>.15 else 'cross, leans -' if a/(c-b)<-.15 else 'cross, near 0']+=1
for k,v in sorted(R.items()): print(k,v)
import subprocess
o=subprocess.run('grep -icE "can.t see it|couldn.t see" IDEAS.md FINDINGS.md HUNCHES.md',shell=True,capture_output=True,text=True).stdout; print(o)
