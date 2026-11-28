import json
W=json.load(open('words.json'))
fix={37:'amó Dios',45:'Hijo',120:'Hijo',122:'Hombre',170:'solo',161:'Versículo',163:'Contexto,',30:'3:16',31:None,32:None}
# "Juan 3, versículo 16" -> show as "Juan 3:16" spanning words 29..32
gold={29,30,31,32,37,46,49,50,60,61,77,82,98,104,107,126,127,136,137,144,163,168}
words=[]
for i,(s,e,w) in enumerate(W):
    if i in fix:
        if fix[i] is None:
            words[-1]['e']=e; continue
        w=fix[i]
    words.append(dict(i=i,s=s,e=e,w=w,g=i in gold))
# 'amó Dios': only 'amó' gold-highlight? keep not gold; 
for x in words:
    if x['i']==37: x['g']=False
keep_together={(49,50),(60,61),(136,137),(29,30),(171,172)}
chunks=[];cur=[]
for k,x in enumerate(words):
    if cur:
        prev=cur[-1]
        brk = len(cur)>=3 or prev['w'][-1] in ',.?' or x['s']-prev['e']>0.35 or len(' '.join(c['w'] for c in cur)+x['w'])>20
        if (prev['i'],x['i']) in keep_together: brk=False
        if brk: chunks.append(cur);cur=[]
    cur.append(x)
chunks.append(cur)
out=[]
for j,c in enumerate(chunks):
    s=c[0]['s']; e=c[-1]['e']+0.25
    if j+1<len(chunks): e=min(max(e,chunks[j+1][0]['s']-0.0 if chunks[j+1][0]['s']-c[-1]['e']<0.6 else e),chunks[j+1][0]['s'])
    out.append(dict(s=round(s,2),e=round(e,2),w=[[x['w'],x['g']] for x in c]))
for o in out: print(o['s'],o['e'],' '.join(('*'+w+'*') if g else w for w,g in o['w']))
open('subs.js','w').write('const SUBS='+json.dumps(out,ensure_ascii=False)+';')
