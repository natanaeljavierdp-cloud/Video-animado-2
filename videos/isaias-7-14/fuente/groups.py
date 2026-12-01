import json
w=json.load(open('words.json'))
fix={'Virgen':'virgen'}
words=[]
for i,(t,a,b) in enumerate(w):
    t=fix.get(t,t)
    words.append(dict(t=t,a=a,b=b))
# fix identical start (La/señal)
for i in range(1,len(words)):
    if words[i]['a']<=words[i-1]['a']: words[i]['a']=round(words[i-1]['a']+0.12,3)
groups=[];cur=[]
for i,x in enumerate(words):
    cur.append(x)
    L=sum(len(y['t']) for y in cur)
    nxt=words[i+1] if i+1<len(words) else None
    end = x['t'][-1] in ',.?' or len(cur)>=4 or nxt is None or L+len(nxt['t'])>17 or (nxt['a']-x['b']>0.35)
    if end: groups.append(cur);cur=[]
out=[]
for gi,g in enumerate(groups):
    nxt=groups[gi+1][0]['a'] if gi+1<len(groups) else 99
    out.append(dict(a=g[0]['a'],e=min(nxt-0.02,g[-1]['b']+0.6,57.05),w=[[x['t'],x['a'],x['b']] for x in g]))
open('data.js','w').write('const SUBS='+json.dumps(out,ensure_ascii=False)+';')
for g in out: print(round(g['a'],2),round(g['e'],2),' '.join(x[0] for x in g['w']))
