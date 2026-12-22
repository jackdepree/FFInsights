"""API-price equivalent of the funnel pilot, request by request (official prices read 2026-12-22)."""
import json,glob,os,re
R=os.path.expanduser('~/.claude/projects/')
P={'opus':(4,5,8,.2,20),'sonnet':(2,2.5,4,.1,10),'haiku':(.1,.125,.2,.01,.5),'haikuL':(.5,.625,1,.05,2.5)}
def files():
    for f in glob.glob(R+'*FFInsights*/**/*.jsonl',recursive=True):
        d=f.replace('\\','/').split('/projects/')[1].split('/')[0]
        m=re.search(r'(funnel-(?:haiku|r2|deep|misses|control)[\w-]*|n25-voe-ad0d09|n26-loose-ends-1edaac)$',d)
        if m: yield m[1],f
    yield 'STRATEGY',R+'C--Users-jacka-Documents-GitHub-FFInsights/464bd7da-2267-4d8f-a340-4eb8f6477482.jsonl'
o={}
for n,f in files():
    s={}
    for l in open(f,encoding='utf-8',errors='ignore'):
        if '"usage"' in l:
            try:j=json.loads(l)
            except: continue
            g=j.get('message') or {}
            if g.get('usage') and 'claude' in str(g.get('model')): s[g['id']]=(g['model'],g['usage'],j.get('timestamp',''))
    for mo,u,ts in s.values():
        k=next(x for x in('opus','sonnet','haiku','fable','mythos') if x in mo)
        if n[:2] in('n2',) and k!='haiku': continue
        if n=='STRATEGY':
            if k!='opus' or ts<'2026-12-22T14:00': continue
        cc=u.get('cache_creation') or {}; h=cc.get('ephemeral_1h_input_tokens') or 0; w=(u.get('cache_creation_input_tokens') or 0)-h
        v=(u.get('input_tokens') or 0,w,h,u.get('cache_read_input_tokens') or 0,u.get('output_tokens') or 0)
        L=k=='haiku' and sum(v[:4])>1e5
        c=sum(a*b for a,b in zip(v,P['haikuL' if L else k]))/1e6
        a=o.setdefault((n,k),[0,0,0,0]); a[0]+=1;a[1]+=sum(v)/1e6;a[2]+=c;a[3]+=L
for k,v in sorted(o.items()): print(k,'requests %d  tokens %.2fM  $%.2f  over-100k requests %d'%tuple(v))
def S(t): x=[v for k,v in o.items() if t(k)]; return '%.1fM $%.2f'%(sum(v[1] for v in x),sum(v[2] for v in x))
print('haiku all',S(lambda k:k[1]=='haiku'));print('haiku round1',S(lambda k:k[1]=='haiku' and 'r2' not in k[0]));print('funnel sonnet',S(lambda k:k[1]=='sonnet' and 'control' not in k[0]));print('control',S(lambda k:'control' in k[0]))
