import json,re
W=json.load(open('words.json'))
FIX={'resultado?':'resultado?','900':'900'}
words=[]
for i,(w,a,b) in enumerate(W):
    words.append([w,a,b])
# correcciones
for i,(w,a,b) in enumerate(words):
    if w=='El' and words[i+1][0]=='resultado?': words[i][0]='¿El'
    if w=='En' and abs(a-26.04)<0.01: words[i][1]=26.6
# capitalización de la marca
for i in range(len(words)-3):
    if [x[0] for x in words[i:i+4]]==['la','ciencia','del','remedio,']:
        words[i][0]='La';words[i+1][0]='Ciencia';words[i+3][0]='Remedio'
        BR=i
GREEN=set('miel limón verdad ciencia cochrane seis estudios 900 niños alivia dormir mejor cubre calma gérmenes vitamina c tibio medias ayuda acompaña remedio creencia casa tos'.split())
RED=set('nunca bebé menor año bacteria peligrosa médico tres semanas fiebre alta respirar cuesta cura importante'.split())
def norm(w): return re.sub(r'[¿?¡!.,]','',w).lower()
chunks=[]; cur=[]
for i,(w,a,b) in enumerate(words):
    cur.append([w,a,b])
    nxt=words[i+1] if i+1<len(words) else None
    end_punct=bool(re.search(r'[.,?!]$',w))
    gap=(nxt[1]-b) if nxt else 9
    if BR<=i<BR+3: continue
    if i==BR-1 or end_punct or len(cur)>=3 or gap>0.3 or (nxt and nxt[0].startswith('¿')):
        chunks.append(cur); cur=[]
if cur: chunks.append(cur)
out=[]
for k,c in enumerate(chunks):
    t0=c[0][1]; t1=chunks[k+1][0][1] if k+1<len(chunks) else 90.3
    t1=min(t1, c[-1][2]+0.6)
    warn = 51.1<=t0<=68.7 or norm(c[0][0]) in ('cura',)
    toks=[]
    for w,a,b in c:
        txt=re.sub(r'[.,]$','',w)
        n=norm(w); col='k'
        if n in RED and (warn or n=='cura'): col='r'
        elif n in GREEN: col='g'
        toks.append([txt,col,a])
    out.append(dict(t0=t0,t1=t1,toks=toks))
json.dump(out,open('subs.json','w'),ensure_ascii=False,indent=0)
for o in out: print(f"{o['t0']:6.2f}-{o['t1']:6.2f} "+' '.join(t+('*' if c=='g' else '!' if c=='r' else '') for t,c,_ in o['toks']))
